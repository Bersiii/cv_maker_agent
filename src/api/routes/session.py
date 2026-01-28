from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from src.features.cv.orchestrator import cv_agent
from src.core.memory import session_manager
from src.api.schemas.session import SessionCreate, SessionResponse, ChatRequest, ChatResponse
import uuid
from datetime import datetime

router = APIRouter()

from src.features.portfolio.orchestrator import portfolio_agent

@router.post("/start", response_model=SessionResponse)
async def start_session(request: SessionCreate):
    """Start a new CV or Portfolio generation session."""
    session_id = str(uuid.uuid4())
    
    # 1. Use provided profile context
    profile_context = request.profile_context
    
    # 2. Initialize session data
    session_data = {
        "session_id": session_id,
        "user_id": request.user_id,
        "session_type": request.session_type, # 'cv' or 'portfolio'
        "status": "discovery",
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
        "profile_context": profile_context,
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
        current_draft=str(session_data.get("current_draft")) if session_data.get("current_draft") else None
    )

@router.post("/{session_id}/chat", response_model=ChatResponse)
async def chat(session_id: str, request: ChatRequest):
    """Send a message to the active agent (CV or Portfolio)."""
    session_data = session_manager.get_session(session_id)
    if not session_data:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session_type = session_data.get("session_type", "cv")

    # 1. Prepare State for LangGraph
    initial_state = {
        "messages": session_data.get("messages", []),
        "profile_context": session_data.get("profile_context", {}),
        "current_config": session_data.get("current_draft") if session_type == "portfolio" else None, # For portfolio
        "current_draft": session_data.get("current_draft") if session_type == "cv" else None, # For CV
        "status": session_data.get("status", "discovery"),
        "user_feedback": request.message if session_data.get("status") == "refinement" else None
    }
    
    # If not a refinement phase, add message as a regular user input
    if initial_state["status"] != "refinement":
        initial_state["messages"].append({"role": "user", "content": request.message})

    # 2. Invoke Correct Agent Loop
    if session_type == "portfolio":
        target_agent = portfolio_agent
    else:
        target_agent = cv_agent
        
    final_state = await target_agent.graph.ainvoke(initial_state)
    
    # 3. Update Session in Redis
    # Handle different output keys
    new_draft = final_state.get("current_config") if session_type == "portfolio" else final_state.get("current_draft")
    
    session_manager.update_session(session_id, {
        "messages": final_state["messages"],
        "current_draft": new_draft, # Normalized storage
        "status": final_state["status"],
        "updated_at": datetime.utcnow().isoformat()
    })
    
    # 4. Return last assistant message
    assistant_response = final_state["messages"][-1]["content"] if final_state["messages"] else "I'm processing."
    
    return ChatResponse(
        response=assistant_response,
        status=final_state["status"],
        updated_at=datetime.utcnow(),
        current_config=final_state.get("current_config"),
        current_draft=final_state.get("current_draft")
    )
