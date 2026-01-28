import asyncio
from typing import List, Dict, Any, Optional
from src.core.config import settings

# SDK Imports
try:
    import openai
    from openai import AsyncOpenAI
except ImportError:
    AsyncOpenAI = None

try:
    import google.generativeai as genai
except ImportError:
    genai = None

class LLMService:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self.client = None
        
        # Initialize Clients
        if self.provider == "gemini":
            if not settings.GEMINI_API_KEY:
                print("⚠️ GEMINI_API_KEY missing!")
            elif genai:
                # User specified gemini-2.5-flash.
                model_name = 'gemini-2.5-flash'
                genai.configure(api_key=settings.GEMINI_API_KEY)
                self.model = genai.GenerativeModel(model_name)
            else:
                print("❌ google-generativeai library not installed.")

        elif self.provider in ["openai", "deepseek"]:
            if not AsyncOpenAI:
                 print("❌ openai library not installed.")
            else:
                api_key = settings.OPENAI_API_KEY if self.provider == "openai" else settings.DEEPSEEK_API_KEY
                base_url = "https://api.openai.com/v1" if self.provider == "openai" else "https://api.deepseek.com/v1"
                
                if api_key:
                    self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)
                else:
                    print(f"⚠️ {self.provider.upper()}_API_KEY missing!")

    async def chat_completion(self, messages: List[Dict[str, str]], stream: bool = False) -> str:
        """Unified Chat Completion using Official SDKs."""
        
        try:
            if self.provider == "gemini":
                return await self._call_gemini(messages)
            else:
                return await self._call_openai(messages)
        except Exception as e:
            print(f"❌ LLM Error: {e}")
            return "I'm having trouble thinking right now. Please try again."

    async def _call_openai(self, messages: List[Dict[str, str]]) -> str:
        if not self.client:
            raise ValueError("OpenAI/DeepSeek Client not initialized.")
            
        import random
        from openai import RateLimitError, APIConnectionError
        
        for attempt in range(5):
            try:
                response = await self.client.chat.completions.create(
                    model="gpt-4o" if self.provider == "openai" else "deepseek-chat",
                    messages=messages,
                    temperature=0.7
                )
                return response.choices[0].message.content
            except RateLimitError as e:
                wait_time = (2 ** attempt) + (random.random() * 0.5)
                print(f"⚠️ OpenAI Rate Limit (Attempt {attempt+1}). Waiting {wait_time:.2f}s...")
                await asyncio.sleep(wait_time)
            except APIConnectionError as e:
                print(f"⚠️ OpenAI Connection Error. Retrying...")
                await asyncio.sleep(1)
                
        raise Exception("OpenAI Rate Limit Exceeded after 5 attempts.")

    async def _call_gemini(self, messages: List[Dict[str, str]]) -> str:
        if not genai:
            raise ValueError("Gemini SDK not installed.")
            
        import random
        from google.api_core import exceptions as google_exceptions
        
        # Convert OpenAI format to Gemini 'contents' format
        # Gemini REQUIRES strictly alternating roles: user, model, user, model...
        # We merge consecutive same-role messages.
        contents = []
        for m in messages:
            # System messages are treated as 'user' but we prefix them
            role = "user" if m["role"] in ["user", "system"] else "model"
            text = m["content"]
            if m["role"] == "system":
                text = f"SYSTEM INSTRUCTION: {text}"
            
            if contents and contents[-1]["role"] == role:
                # Merge with previous message
                contents[-1]["parts"][0]["text"] += f"\n\n{text}"
            else:
                contents.append({
                    "role": role,
                    "parts": [{"text": text}]
                })

        for attempt in range(5):
            try:
                # Use generate_content_async
                response = await self.model.generate_content_async(
                    contents=contents,
                    generation_config={"temperature": 0.5}
                )
                
                if not response.text:
                    print("⚠️ Gemini returned empty text (Possible safety filter).")
                    return ""
                    
                return response.text
            except google_exceptions.ResourceExhausted as e:
                wait_time = (2 ** attempt) + (random.random() * 0.5)
                print(f"⚠️ Gemini Rate Limit. Waiting {wait_time:.2f}s...")
                await asyncio.sleep(wait_time)
            except google_exceptions.InvalidArgument as e:
                print(f"❌ Gemini Invalid Argument: {e}")
                # print(f"Payload sent: {json.dumps(contents, indent=2)}")
                raise e
            except Exception as e:
                print(f"⚠️ Gemini Error (Attempt {attempt+1}): {e}")
                await asyncio.sleep(1)
                
        raise Exception("Gemini failed after 5 attempts.")

llm_service = LLMService()
