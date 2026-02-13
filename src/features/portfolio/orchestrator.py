from typing import TypedDict, List, Dict, Any, Annotated, Optional
from langgraph.graph import StateGraph, END
from src.services.llm_service import llm_service
from src.features.portfolio.prompts import SYSTEM_PROMPT, DISCOVERY_PROMPT, DRAFTING_PROMPT, PORTFOLIO_EVALUATOR_PROMPT
import json

class PortfolioState(TypedDict):
    messages: List[Dict[str, str]]
    profile_context: Dict[str, Any]
    current_config: Optional[Dict[str, Any]] # The PortfolioConfig JSON
    status: str # discovery, drafting, refinement
    user_feedback: Optional[str]

class PortfolioAgent:
    def __init__(self):
        self.graph = self.build_graph()

    def build_graph(self):
        workflow = StateGraph(PortfolioState)

        workflow.add_node("discovery", self.discovery_node)
        workflow.add_node("drafting", self.drafting_node)
        workflow.add_node("refinement", self.refinement_node)

        workflow.set_entry_point("discovery")

        workflow.add_conditional_edges(
            "discovery",
            self.should_draft,
            {
                "continue": END, # STOP and wait for user input
                "draft": "drafting"
            }
        )
        
        workflow.add_edge("drafting", "refinement")
        workflow.add_edge("refinement", END) # In a real loop, this would circle back

        return workflow.compile()

    async def discovery_node(self, state: PortfolioState):
        """Ask questions to determine Theme and Top Projects."""
        messages = state["messages"]
        context = state["profile_context"]
        
        # Determine if we have enough info to draft
        # In a real system, we ask the LLM "Is the user ready?"
        # Here we use a stronger prompt check
        # Use JSON mode to force a decision + response
        decision_prompt = f"""{SYSTEM_PROMPT}
        
        Analyze the conversation history. Check if:
        1. The user has provided enough info (Theme + Projects).
        2. OR the user has explicitly asked to start drafting/generating (e.g. "draft it", "go ahead", "make it").
        
        Output valid JSON ONLY:
        {{
            "thought": "brief reasoning",
            "ready_to_draft": boolean,
            "reply": "The response to the user. If ready_to_draft is true, acknowledge briefly (e.g. 'Understood, starting the draft...'). If false, ask the next question."
        }}
        """
        
        response_text = await llm_service.chat_completion(
            messages=[{"role": "system", "content": decision_prompt}] + messages,
            json_mode=True
        )
        
        try:
            # Clean up potential markdown formatting or prefix text
            json_str = response_text
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0]
            elif "```" in json_str:
                 json_str = json_str.split("```")[1].split("```")[0]
            
            clean_json = json_str.strip()
            decision = json.loads(clean_json)
            
            if decision.get("ready_to_draft") is True:
                 return {"status": "drafting"}
            
            # Normal conversation flow
            reply = decision.get("reply", response_text)
            state["messages"].append({"role": "assistant", "content": reply})
            return {"messages": state["messages"], "status": "discovery"}
            
        except (json.JSONDecodeError, KeyError, IndexError):
            # Fallback for non-JSON models or messy output
            print(f"⚠️ JSON Parse Error, using text fallback. Raw: {response_text[:100]}...")
            
            # Heuristic fallback: if the AI sounds ready or mentions drafting
            if "start" in response_text.lower() and "draft" in response_text.lower():
                 return {"status": "drafting"}
                 
            state["messages"].append({"role": "assistant", "content": response_text})
            return {"messages": state["messages"], "status": "discovery"}

    def should_draft(self, state: PortfolioState):
        # Check if discovery node signaled a switch
        if state.get("status") == "drafting":
            return "draft"
        return "continue"

    def _clean_json(self, text: str) -> str:
        """Strip markdown fences from LLM JSON output."""
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0]
        elif "```" in text:
            text = text.split("```")[1].split("```")[0]
        return text.strip()

    async def drafting_node(self, state: PortfolioState):
        """Generate the JSON config with bounded self-refinement (Evaluator-Optimizer)."""
        context = state["profile_context"]
        messages = state["messages"]

        MAX_ITERATIONS = 3
        QUALITY_THRESHOLD = 8

        current_config = None
        critique_context = ""

        for attempt in range(1, MAX_ITERATIONS + 1):
            # ── STEP 1: GENERATE (or REFINE) ──
            if attempt == 1:
                prompt = f"""{DRAFTING_PROMPT}

Instructions:
- Detect Category: 'developer', 'designer', 'marketer', or 'general'.
- Theme: Match user preference or default to 'modern'.
- OUTPUT VALID JSON ONLY matching the schema.

Context: {json.dumps(context, default=str)}
Conversation History: {json.dumps(messages[-4:], default=str)}
"""
            else:
                prompt = f"""{DRAFTING_PROMPT}

--- EVALUATOR FEEDBACK (apply these improvements) ---
{critique_context}
--- END FEEDBACK ---

Previous config (improve upon this):
{json.dumps(current_config, indent=2)}

Context: {json.dumps(context, default=str)}

Generate an IMPROVED version addressing ALL the feedback above. Output VALID JSON ONLY."""

            response = await llm_service.chat_completion(
                messages=[{"role": "system", "content": SYSTEM_PROMPT}] + [{"role": "user", "content": prompt}],
                json_mode=True
            )

            try:
                data = json.loads(self._clean_json(response))

                # Unwrap if LLM wraps in 'PortfolioConfig' key
                if isinstance(data, dict):
                    if "PortfolioConfig" in data:
                        data = data["PortfolioConfig"]
                    elif len(data) == 1 and isinstance(list(data.values())[0], dict):
                        data = list(data.values())[0]

                # Ensure tech_stack exists for all projects
                if "projects" in data and isinstance(data["projects"], list):
                    for project in data["projects"]:
                        if "tech_stack" not in project:
                            project["tech_stack"] = ["Technology"]

                # Validate against Pydantic Schema
                from src.api.schemas.portfolio import PortfolioConfig
                validated_config = PortfolioConfig(**data)
                current_config = validated_config.model_dump()
                print(f"✅ [GENERATE] Portfolio config produced (iteration {attempt}/{MAX_ITERATIONS})")

            except Exception as e:
                print(f"❌ [GENERATE] Portfolio JSON/schema error (iteration {attempt}): {e}")
                if current_config is None:
                    return {
                        "status": "discovery",
                        "messages": state["messages"] + [{"role": "assistant", "content": "I tried to generate your portfolio but the structure was slightly off. Let's try refining the details a bit more?"}]
                    }
                break  # Use whatever config we have

            # ── STEP 2: EVALUATE ──
            eval_response = await llm_service.chat_completion(
                messages=[{"role": "user", "content": PORTFOLIO_EVALUATOR_PROMPT.format(draft=json.dumps(current_config, indent=2))}],
                json_mode=True
            )

            try:
                evaluation = json.loads(self._clean_json(eval_response))
                score = evaluation.get("overall_score", 10)
                issues = evaluation.get("issues", [])
                suggestions = evaluation.get("suggestions", [])
                print(f"🔍 [EVALUATE] Score: {score}/10 | Issues: {len(issues)} | Iteration {attempt}/{MAX_ITERATIONS}")

                if score >= QUALITY_THRESHOLD:
                    print(f"🏆 [EVALUATE] Quality threshold met ({score} >= {QUALITY_THRESHOLD}). Finalizing.")
                    break

                if attempt < MAX_ITERATIONS:
                    critique_context = f"Score: {score}/10\nIssues: {chr(10).join('- ' + i for i in issues)}\nSuggestions: {chr(10).join('- ' + s for s in suggestions)}"
                    print(f"🔄 [REFINE] Feeding critique back for iteration {attempt + 1}...")
                else:
                    print(f"⏹️ [EVALUATE] Max iterations reached. Using current config (score: {score}).")

            except Exception as e:
                print(f"⚠️ [EVALUATE] Could not parse evaluation: {e}. Using current config.")
                break

        return {
            "current_config": current_config,
            "status": "refinement",
            "messages": state["messages"] + [{"role": "assistant", "content": f"I've generated and refined your portfolio with the **{current_config.get('theme', 'modern')}** theme. How does it look?"}]
        }

    async def refinement_node(self, state: PortfolioState):
        # Apply feedback to JSON
        # This would use a REFINEMENT_PROMPT to modify keys in 'current_config'
        return {"status": "refinement"}

portfolio_agent = PortfolioAgent()
