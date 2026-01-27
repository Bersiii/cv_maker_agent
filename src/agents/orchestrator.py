from typing import TypedDict, List, Dict, Any, Annotated, Optional
from langgraph.graph import StateGraph, END
from src.services.llm_service import llm_service
from src.agents.prompts import SYSTEM_PROMPT, DISCOVERY_PROMPT, DRAFTING_PROMPT, REFINEMENT_PROMPT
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
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT.format(profile_context=json.dumps(state['profile_context']))},
            {"role": "user", "content": DISCOVERY_PROMPT}
        ]
        # Include history
        messages.extend(state['messages'][-5:]) 
        
        response = await llm_service.chat_completion(messages)
        
        # Simple heuristic: if the AI response is short or asks questions, stay in discovery
        # In a real app, we'd use a more robust classifier or tool call
        return {
            "messages": state['messages'] + [{"role": "assistant", "content": response}],
            "status": "discovery"
        }

    async def drafting_node(self, state: AgentState):
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT.format(profile_context=json.dumps(state['profile_context']))},
            {"role": "user", "content": DRAFTING_PROMPT}
        ]
        # Include history to capture user's answers
        messages.extend(state['messages'])
        
        response = await llm_service.chat_completion(messages)
        return {
            "current_draft": response,
            "messages": state['messages'] + [{"role": "assistant", "content": "I've generated a draft of your CV. Have a look!"}],
            "status": "refinement"
        }

    async def refinement_node(self, state: AgentState):
        if not state.get("user_feedback"):
            return state

        messages = [
            {"role": "system", "content": REFINEMENT_PROMPT.format(
                user_feedback=state["user_feedback"],
                current_draft=state["current_draft"]
            )}
        ]
        
        response = await llm_service.chat_completion(messages)
        return {
            "current_draft": response,
            "messages": state['messages'] + [{"role": "assistant", "content": "I've updated the draft based on your feedback."}],
            "status": "refinement"
        }

    def should_draft(self, state: AgentState):
        # Dummy logic: after 3 messages or if user says "draft it", move to drafting
        if len(state['messages']) > 4 or "draft" in state['messages'][-1]['content'].lower():
            return "draft"
        return "continue"

cv_agent = CVAgent()
