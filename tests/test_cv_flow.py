import asyncio
import httpx
import json

BASE_URL = "http://localhost:8001/api/v1/session"

async def test_cv_flow():
    async with httpx.AsyncClient(timeout=180.0) as client:
        print("\n--- 0. Checking Service Health ---")
        try:
            health = await client.get("http://localhost:8001/health")
            print(f"✅ Service Health: {health.json()}")
        except Exception as e:
            print(f"❌ Service Unreachable: {e}")
            return

        print("\n--- 1. Testing CV Session Start ---")
        profile_data = {
            "full_name": "Samuel L. Jackson",
            "email": "samuel@example.com",
            "phone": "+251 911 22 33 44",
            "bio": "Experienced Actor and Developer.",
            "experience": [
                {
                    "title": "Lead Developer",
                    "company": "Pulp Fiction Tech",
                    "location": "Addis Ababa",
                    "period": "2015 - 2023",
                    "description": "Led a team of developers to build high-performance systems."
                }
            ],
            "education": [
                {
                    "name": "Addis Ababa University",
                    "degree": "B.Sc. in Computer Science",
                    "year": "2014"
                }
            ],
            "skills": ["Python", "Docker", "FastAPI"]
        }
        
        start_res = await client.post(f"{BASE_URL}/start", json={
            "user_id": "test_user_cv",
            "profile_context": profile_data,
            "session_type": "cv"
        })
        start_data = start_res.json()
        session_id = start_data["session_id"]
        print(f"✅ Session Started: {session_id} (Status: {start_data['status']})")

        print("\n--- 2. Testing CV Discovery Chat ---")
        chat_res = await client.post(f"{BASE_URL}/{session_id}/chat", json={
            "message": "I want to highlight my leadership skills and my work on Pulp Fiction Tech."
        })
        chat_data = chat_res.json()
        print(f"User: I want to highlight leadership and Pulp Fiction Tech.")
        print(f"🤖 Agent: {chat_data['response']}")
        print(f"   Status: {chat_data['status']}")

        print("\n--- 3. Testing CV Drafting Trigger ---")
        chat_res = await client.post(f"{BASE_URL}/{session_id}/chat", json={
            "message": "Yes, I'm ready. Please draft my CV now."
        })
        chat_data = chat_res.json()
        print(f"User: Yes, I'm ready. Please draft my CV now.")
        print(f"🤖 Agent: {chat_data['response']}")
        
        if chat_data.get("current_draft"):
            try:
                # current_draft is a stringified JSON for CVs (to allow Markdown or JSON)
                cv_json = json.loads(chat_data["current_draft"])
                print(f"📄 CV JSON Generated: {json.dumps(cv_json, indent=2)[:500]}... (truncated)")
            except:
                print(f"📄 CV Draft Generated (Raw): {chat_data['current_draft'][:200]}...")
        else:
            print("⚠️ No CV Draft returned.")
            
        print(f"   Status: {chat_data['status']}")

if __name__ == "__main__":
    asyncio.run(test_cv_flow())
