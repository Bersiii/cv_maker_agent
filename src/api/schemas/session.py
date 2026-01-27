from pydantic import BaseModel
from typing import List, Optional, Any
from datetime import datetime

class SessionCreate(BaseModel):
    user_id: str
    token: str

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
