from typing import TypedDict, List, Dict, Any, Annotated, Optional
from langgraph.graph import StateGraph, END
from src.services.llm_service import llm_service
from src.features.cv.prompts import SYSTEM_PROMPT, DISCOVERY_PROMPT, DRAFTING_PROMPT, REFINEMENT_PROMPT, CV_EVALUATOR_PROMPT
import json

class AgentState(TypedDict):
    messages: List[Dict[str, str]]
    profile_context: Dict[str, Any]
    current_draft: Optional[str]
    status: str # discovery, drafting, refinement, completed
    user_feedback: Optional[str]

class CVAgent:
    def __init__(self):
        self._build_graph()

    def _build_graph(self):
        workflow = StateGraph(AgentState)

        # Define Nodes
        workflow.add_node("discovery", self.discovery_node)
        workflow.add_node("drafting", self.drafting_node)
        workflow.add_node("refinement", self.refinement_node)

        # Define Edges
        workflow.set_entry_point("discovery")
        
        # Transition logic
        workflow.add_conditional_edges(
            "discovery",
            self.should_draft,
            {
                "continue": END,  # STOP and wait for next user message
                "draft": "drafting"
            }
        )
        
        workflow.add_edge("drafting", "refinement")
        workflow.add_edge("refinement", END)

        self.graph = workflow.compile()

    async def discovery_node(self, state: AgentState):
        """Ask questions or decide to draft."""
        messages = state["messages"]
        context = state["profile_context"]
        
        decision_prompt = f"""{SYSTEM_PROMPT.format(profile_context=json.dumps(context))}
        
        Analyze the conversation. Check if:
        1. We have enough info to build a professional CV (Experience, Education, Skills).
        2. OR the user has explicitly asked to draft/generate.
        
        Output valid JSON ONLY:
        {{
            "thought": "reasoning",
            "ready_to_draft": boolean,
            "reply": "The response to the user. If ready_to_draft is true, acknowledge briefly. If false, ask the next question."
        }}
        """
        
        response_text = await llm_service.chat_completion(
            messages=[{"role": "system", "content": decision_prompt}] + messages,
            json_mode=True
        )
        
        # Guard: if LLM returned its error fallback, don't try to parse as JSON
        if response_text.startswith("I'm having trouble"):
            state["messages"].append({"role": "assistant", "content": response_text})
            return {"messages": state["messages"], "status": "discovery"}
        
        try:
            # Clean JSON
            json_str = response_text
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0]
            elif "```" in json_str:
                 json_str = json_str.split("```")[1].split("```")[0]
            
            decision = json.loads(json_str.strip())
            
            if decision.get("ready_to_draft") is True:
                 return {"status": "drafting"}
            
            state["messages"].append({"role": "assistant", "content": decision.get("reply", response_text)})
            return {"messages": state["messages"], "status": "discovery"}
            
        except Exception as e:
            print(f"⚠️ CV Discovery JSON Error: {e}")
            print(f"   Raw Response Truncated: {response_text[:200]}...")
            state["messages"].append({"role": "assistant", "content": response_text})
            return {"messages": state["messages"], "status": "discovery"}

    def _clean_json(self, text: str) -> str:
        """Strip markdown fences from LLM JSON output."""
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0]
        elif "```" in text:
            text = text.split("```")[1].split("```")[0]
        return text.strip()

    async def drafting_node(self, state: AgentState):
        """Generate the full CV JSON with bounded self-refinement (Evaluator-Optimizer)."""
        messages = state["messages"]
        context = state["profile_context"]
        system_msg = SYSTEM_PROMPT.format(profile_context=json.dumps(context))
        
        MAX_ITERATIONS = 3
        QUALITY_THRESHOLD = 8
        
        current_draft = None
        critique_context = ""  # Accumulates evaluator feedback
        
        for attempt in range(1, MAX_ITERATIONS + 1):
            # ── STEP 1: GENERATE (or REFINE) ──
            if attempt == 1:
                gen_prompt = DRAFTING_PROMPT
            else:
                gen_prompt = f"""{DRAFTING_PROMPT}

--- EVALUATOR FEEDBACK (apply these improvements) ---
{critique_context}
--- END FEEDBACK ---

Previous draft (improve upon this):
{json.dumps(current_draft, indent=2)}

Generate an IMPROVED version addressing ALL the feedback above. Output VALID JSON ONLY."""
            
            response = await llm_service.chat_completion(
                messages=[{"role": "system", "content": system_msg},
                          {"role": "user", "content": gen_prompt}] + messages[-5:],
                json_mode=True
            )
            
            try:
                current_draft = json.loads(self._clean_json(response))
                print(f"✅ [GENERATE] CV draft produced (iteration {attempt}/{MAX_ITERATIONS})")
            except Exception as e:
                print(f"❌ [GENERATE] CV JSON parse error (iteration {attempt}): {e}")
                if current_draft is None:
                    return {
                        "status": "discovery",
                        "messages": state["messages"] + [{"role": "assistant", "content": "I tried to draft your CV but the data was slightly complex. Let's provide a bit more detail?"}]
                    }
                break  # Use whatever draft we have
            
            # ── STEP 2: EVALUATE ──
            eval_response = await llm_service.chat_completion(
                messages=[{"role": "user", "content": CV_EVALUATOR_PROMPT.format(draft=json.dumps(current_draft, indent=2))}],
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
                    print(f"⏹️ [EVALUATE] Max iterations reached. Using current draft (score: {score}).")
                    
            except Exception as e:
                print(f"⚠️ [EVALUATE] Could not parse evaluation: {e}. Using current draft.")
                break
        
        return {
            "current_draft": json.dumps(current_draft),
            "messages": state["messages"] + [{"role": "assistant", "content": "I've generated and refined a draft of your CV. How does it look?"}],
            "status": "refinement"
        }

    async def refinement_node(self, state: AgentState):
        if not state.get("user_feedback"):
            return state

        response = await llm_service.chat_completion(
            messages=[{"role": "system", "content": REFINEMENT_PROMPT.format(
                user_feedback=state["user_feedback"],
                current_draft=state["current_draft"]
            )}],
            json_mode=True
        )
        
        try:
            # Clean JSON
            json_str = response
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0]
            elif "```" in json_str:
                 json_str = json_str.split("```")[1].split("```")[0]
            
            updated_cv = json.loads(json_str.strip())
            
            return {
                "current_draft": json.dumps(updated_cv),
                "messages": state["messages"] + [{"role": "assistant", "content": "I've updated the draft based on your feedback."}],
                "status": "refinement"
            }
        except Exception:
             return state

    def should_draft(self, state: AgentState):
        if state.get("status") == "drafting":
            return "draft"
        return "continue"

cv_agent = CVAgent()
