from pydantic import BaseModel
from typing import List, Optional, Any, Dict
from datetime import datetime
from typing import Literal

class SessionCreate(BaseModel):
    user_id: str
    profile_context: Dict[str, Any] # Full user profile & portfolio data
    session_type: Literal["cv", "portfolio"] = "cv"

class MessageCreate(BaseModel):
    role: str
    content: str

class SessionResponse(BaseModel):
    session_id: str
    status: str
    created_at: datetime
    updated_at: datetime
    messages: List[dict] = []
    current_draft: Optional[str] = None

class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str
    status: str
    updated_at: datetime
    current_config: Optional[Dict[str, Any]] = None
    current_draft: Optional[str] = None
