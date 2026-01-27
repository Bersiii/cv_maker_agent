import httpx
from typing import List, Dict, Any, Optional
from src.core.config import settings

class LLMService:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self.api_key = settings.OPENAI_API_KEY if self.provider == "openai" else settings.DEEPSEEK_API_KEY
        self.base_url = "https://api.openai.com/v1" if self.provider == "openai" else "https://api.deepseek.com/v1"
    
    async def chat_completion(self, messages: List[Dict[str, str]], stream: bool = False) -> Any:
        """Call the LLM API for chat completion."""
        async with httpx.AsyncClient() as client:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            payload = {
                "model": "gpt-4o" if self.provider == "openai" else "deepseek-chat",
                "messages": messages,
                "stream": stream,
                "temperature": 0.7
            }
            
            try:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=60.0
                )
                response.raise_for_status()
                result = response.json()
                return result["choices"][0]["message"]["content"]
            except httpx.HTTPError as e:
                print(f"LLM API Error: {e}")
                return "I'm having trouble connecting to my brain right now. Please try again in a moment."

llm_service = LLMService()
