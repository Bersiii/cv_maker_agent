import redis
import json
from src.core.config import settings

class SessionManager:
    def __init__(self):
        self.redis = redis.from_url(settings.REDIS_URL, decode_responses=True)
    
    def get_session(self, session_id: str) -> dict:
        """Fetch session data from Redis."""
        data = self.redis.get(f"cv_session:{session_id}")
        if data:
            return json.loads(data)
        return {}
    
    def save_session(self, session_id: str, data: dict, expire: int = 3600):
        """Save session data to Redis with an expiration time (default 1 hour)."""
        self.redis.set(f"cv_session:{session_id}", json.dumps(data), ex=expire)
    
    def update_session(self, session_id: str, updates: dict):
        """Merge updates into existing session data."""
        current = self.get_session(session_id)
        current.update(updates)
        self.save_session(session_id, current)

    def add_message(self, session_id: str, role: str, content: str):
        """Add a message to the conversation history in the session."""
        session = self.get_session(session_id)
        if "messages" not in session:
            session["messages"] = []
        session["messages"].append({"role": role, "content": content})
        self.save_session(session_id, session)

session_manager = SessionManager()
