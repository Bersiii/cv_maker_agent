from typing import TypedDict, List, Dict, Any, Annotated, Optional
from langgraph.graph import StateGraph, END
from src.services.llm_service import llm_service
from src.features.cv.prompts import SYSTEM_PROMPT, DISCOVERY_PROMPT, DRAFTING_PROMPT, REFINEMENT_PROMPT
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
                "continue": "discovery",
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
            messages=[{"role": "system", "content": decision_prompt}] + messages
        )
        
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

    async def drafting_node(self, state: AgentState):
        """Generate the full CV JSON."""
        messages = state["messages"]
        context = state["profile_context"]
        
        response = await llm_service.chat_completion(
            messages=[{"role": "system", "content": SYSTEM_PROMPT.format(profile_context=json.dumps(context))},
                      {"role": "user", "content": DRAFTING_PROMPT}] + messages[-5:]
        )
        
        try:
            # Clean JSON
            json_str = response
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0]
            elif "```" in json_str:
                 json_str = json_str.split("```")[1].split("```")[0]
            
            cv_json = json.loads(json_str.strip())
            
            return {
                "current_draft": json.dumps(cv_json), # Store as string for flexibility
                "messages": state["messages"] + [{"role": "assistant", "content": "I've generated a draft of your CV. How does it look?"}],
                "status": "refinement"
            }
        except Exception as e:
             print(f"❌ CV Drafting JSON Error: {e}")
             return {
                 "status": "discovery",
                 "messages": state["messages"] + [{"role": "assistant", "content": "I tried to draft your CV but the data was slightly complex. Let's provide a bit more detail?"}]
             }

    async def refinement_node(self, state: AgentState):
        if not state.get("user_feedback"):
            return state

        response = await llm_service.chat_completion(
            messages=[{"role": "system", "content": REFINEMENT_PROMPT.format(
                user_feedback=state["user_feedback"],
                current_draft=state["current_draft"]
            )}]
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
