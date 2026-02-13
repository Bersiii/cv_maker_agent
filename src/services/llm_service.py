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
    from google import genai
    from google.genai import types
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

class LLMService:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self.openai_client = None
        self.genai_client = None
        
        # Initialize Clients
        if self.provider == "gemini":
            if not settings.GEMINI_API_KEY:
                print("⚠️ GEMINI_API_KEY missing!")
            elif HAS_GENAI:
                self.genai_client = genai.Client(api_key=settings.GEMINI_API_KEY)
                print("✅ Gemini SDK initialized (google-genai, model: gemini-2.0-flash)")
            else:
                print("❌ google-genai library not installed. Run: pip install google-genai")

        elif self.provider in ["openai", "deepseek"]:
            if not AsyncOpenAI:
                 print("❌ openai library not installed.")
            else:
                api_key = settings.OPENAI_API_KEY if self.provider == "openai" else settings.DEEPSEEK_API_KEY
                base_url = "https://api.openai.com/v1" if self.provider == "openai" else "https://api.deepseek.com/v1"
                
                if api_key:
                    self.openai_client = AsyncOpenAI(api_key=api_key, base_url=base_url)
                    print(f"✅ {self.provider.capitalize()} SDK initialized")
                else:
                    print(f"⚠️ {self.provider.upper()}_API_KEY missing!")

    async def chat_completion(self, messages: List[Dict[str, str]], stream: bool = False, json_mode: bool = False) -> str:
        """Unified Chat Completion using Official SDKs.
        Args:
            json_mode: When True, forces the LLM to return valid JSON.
        """
        
        try:
            if self.provider == "gemini":
                return await self._call_gemini(messages, json_mode=json_mode)
            else:
                return await self._call_openai(messages, json_mode=json_mode)
        except Exception as e:
            print(f"❌ LLM Error: {e}")
            return "I'm having trouble thinking right now. Please try again."

    async def _call_openai(self, messages: List[Dict[str, str]], json_mode: bool = False) -> str:
        if not self.openai_client:
            raise ValueError("OpenAI/DeepSeek Client not initialized.")
            
        import random
        from openai import RateLimitError, APIConnectionError
        
        kwargs = {
            "model": "gpt-4o" if self.provider == "openai" else "deepseek-chat",
            "messages": messages,
            "temperature": 0.7,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        
        for attempt in range(5):
            try:
                response = await self.openai_client.chat.completions.create(**kwargs)
                return response.choices[0].message.content
            except RateLimitError as e:
                wait_time = (2 ** attempt) + (random.random() * 0.5)
                print(f"⚠️ OpenAI Rate Limit (Attempt {attempt+1}). Waiting {wait_time:.2f}s...")
                await asyncio.sleep(wait_time)
            except APIConnectionError as e:
                print(f"⚠️ OpenAI Connection Error. Retrying...")
                await asyncio.sleep(1)
                
        raise Exception("OpenAI Rate Limit Exceeded after 5 attempts.")

    async def _call_gemini(self, messages: List[Dict[str, str]], json_mode: bool = False) -> str:
        """Call Gemini using the new google-genai SDK (client.aio.models.generate_content)."""
        if not self.genai_client:
            raise ValueError("Gemini Client not initialized. Check GEMINI_API_KEY.")
            
        import random
        
        # --- Separate system instructions from conversation messages ---
        system_parts = []
        conversation_parts = []
        for m in messages:
            if m["role"] == "system":
                system_parts.append(m["content"])
            else:
                role = "user" if m["role"] == "user" else "model"
                conversation_parts.append(
                    types.Content(role=role, parts=[types.Part(text=m["content"])])
                )

        # Merge consecutive same-role messages (Gemini requires alternating roles)
        merged = []
        for msg in conversation_parts:
            if merged and merged[-1].role == msg.role:
                # Combine text parts
                merged[-1].parts.append(msg.parts[0])
            else:
                merged.append(msg)
        
        # Ensure conversation starts with 'user' role (Gemini requirement)
        if not merged or merged[0].role != "user":
            merged.insert(0, types.Content(role="user", parts=[types.Part(text="Hello")]))
        
        # Build generation config
        system_text = "\n\n".join(system_parts) if system_parts else None
        config = types.GenerateContentConfig(
            system_instruction=system_text,
            temperature=0.5,
        )
        if json_mode:
            config.response_mime_type = "application/json"

        for attempt in range(5):
            try:
                response = await self.genai_client.aio.models.generate_content(
                    model="gemini-2.0-flash",
                    contents=merged,
                    config=config,
                )
                
                if not response.text:
                    print("⚠️ Gemini returned empty text (Possible safety filter).")
                    return ""
                    
                return response.text
                
            except Exception as e:
                error_str = str(e).lower()
                error_type = type(e).__name__
                print(f"⚠️ Gemini Error [{error_type}] (Attempt {attempt+1}/5): {e}")
                if "resource" in error_str and "exhaust" in error_str:
                    wait_time = (2 ** attempt) + (random.random() * 0.5)
                    print(f"   → Rate limited. Waiting {wait_time:.2f}s...")
                    await asyncio.sleep(wait_time)
                elif "invalid" in error_str and "argument" in error_str:
                    raise e
                else:
                    if attempt < 4:
                        await asyncio.sleep(1)
                    else:
                        raise e
                
        raise Exception("Gemini failed after 5 attempts.")

llm_service = LLMService()
