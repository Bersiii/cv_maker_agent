import httpx
import asyncio
import json

BASE_URL = "http://localhost:8001/api/v1/session"

# Mock Data simulating what the backend would send
MOCK_PROFILE_CONTEXT = {
    "profile": {
        "full_name": "Alex Debele",
        "title": "Full Stack Developer",
        "skills": ["React", "Node.js", "Python", "Docker"],
        "bio": "Passionate developer with 5 years experience building scalable apps."
    },
    "portfolio": {
        "projects": [
            {"title": "E-Commerce App", "desc": "Built with MERN stack", "url": "github.com/alex/shop"},
            {"title": "EthioLance", "desc": "Freelance marketplace", "url": "github.com/alex/ethiolance"}
        ]
    }
}

async def run_test():
    async with httpx.AsyncClient(timeout=180.0) as client:
        # 0. Health Check
        print("\n--- 0. Checking Service Health ---")
        try:
            health = await client.get("http://localhost:8001/health")
            print(f"✅ Service Health: {health.json()}")
        except Exception as e:
            print(f"❌ Service Unreachable: {e}")
            return

        print("\n--- 1. Testing Portfolio Session Start ---")
        try:
            response = await client.post(f"{BASE_URL}/start", json={
                "user_id": "test_user_123",
                "session_type": "portfolio",
                "profile_context": MOCK_PROFILE_CONTEXT
            })
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            print(f"FAILED: {e.response.text}")
            return
            
        data = response.json()
        session_id = data["session_id"]
        print(f"✅ Session Started: {session_id} (Status: {data['status']})")
        
        print("\n--- 2. Testing Discovery Chat ---")
        chat_msg = "I want a cyberpunk theme that highlights my EthioLance project."
        print(f"User: {chat_msg}")
        
        try:
            chat_res = await client.post(f"{BASE_URL}/{session_id}/chat", json={
                "message": chat_msg
            })
            chat_res.raise_for_status()
            chat_data = chat_res.json()
            print(f"🤖 Agent: {chat_data['response']}")
            print(f"   Status: {chat_data['status']}")
        except httpx.HTTPStatusError as e:
            print(f"FAILED: {e.response.text}")

        print("\n--- 3. Testing Drafting Trigger ---")
        # Force a draft trigger with a direct command
        try:
            chat_res = await client.post(f"{BASE_URL}/{session_id}/chat", json={
                "message": "Yes, those projects are correct. Please draft it now."
            })
            chat_res.raise_for_status()
            chat_data = chat_res.json()
            print(f"🤖 Agent: {chat_data['response']}")
            
            if chat_data.get("current_config"):
                print(f"📄 JSON Generated: {json.dumps(chat_data['current_config'], indent=2)[:500]}... (truncated)")
            else:
                print("⚠️ No JSON Config returned.")
                
            print(f"   Status: {chat_data['status']}")
        except httpx.HTTPStatusError as e:
             print(f"FAILED: {e.response.text}")
        
if __name__ == "__main__":
    asyncio.run(run_test())
