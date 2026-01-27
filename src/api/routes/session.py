from fastapi import APIRouter, HTTPException, Depends
from src.api.schemas.session import SessionCreate, SessionResponse, ChatRequest, ChatResponse
from src.core.memory import session_manager
from src.agents.tools.profile_fetcher import ProfileFetcher
from datetime import datetime
from src.agents.orchestrator import cv_agent
import uuid

router = APIRouter()

@router.post("/start", response_model=SessionResponse)
async def start_session(request: SessionCreate):
    """Start a new CV generation session and load profile context."""
    session_id = str(uuid.uuid4())
    
    # 1. Fetch profile context
    fetcher = ProfileFetcher(token=request.token)
    profile = await fetcher.get_profile()
    portfolio = await fetcher.get_portfolio()
    
    # 2. Initialize session data
    session_data = {
        "session_id": session_id,
        "user_id": request.user_id,
        "status": "discovery",
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
        "profile_context": {
            "profile": profile,
            "portfolio": portfolio
        },
        "messages": [],
        "current_draft": None
    }
    
    # 3. Save to Redis
    session_manager.save_session(session_id, session_data)
    
    return SessionResponse(
        session_id=session_id,
        status="discovery",
        created_at=datetime.fromisoformat(session_data["created_at"]),
        updated_at=datetime.fromisoformat(session_data["updated_at"]),
        messages=[]
    )

@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str):
    """Retrieve current session state."""
    session_data = session_manager.get_session(session_id)
    if not session_data:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return SessionResponse(
        session_id=session_id,
        status=session_data["status"],
        created_at=datetime.fromisoformat(session_data["created_at"]),
        updated_at=datetime.fromisoformat(session_data["updated_at"]),
        messages=session_data.get("messages", []),
        current_draft=session_data.get("current_draft")
    )

@router.post("/{session_id}/chat", response_model=ChatResponse)
async def chat(session_id: str, request: ChatRequest):
    """Send a message to the agent and trigger the LangGraph loop."""
    session_data = session_manager.get_session(session_id)
    if not session_data:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # 1. Prepare State for LangGraph
    initial_state = {
        "messages": session_data.get("messages", []),
        "profile_context": session_data.get("profile_context", {}),
        "current_draft": session_data.get("current_draft"),
        "status": session_data.get("status", "discovery"),
        "user_feedback": request.message if session_data.get("status") == "refinement" else None
    }
    
    # If not a refinement phase, add message as a regular user input
    if initial_state["status"] != "refinement":
        initial_state["messages"].append({"role": "user", "content": request.message})

    # 2. Invoke Agent Loop
    # We use 'ainvoke' for async execution of the graph
    final_state = await cv_agent.graph.ainvoke(initial_state)
    
    # 3. Update Session in Redis
    session_manager.update_session(session_id, {
        "messages": final_state["messages"],
        "current_draft": final_state["current_draft"],
        "status": final_state["status"],
        "updated_at": datetime.utcnow().isoformat()
    })
    
    # 4. Return last assistant message
    assistant_response = final_state["messages"][-1]["content"] if final_state["messages"] else "I'm processing your request."
    
    return ChatResponse(
        response=assistant_response,
        status=final_state["status"],
        updated_at=datetime.utcnow()
    )
