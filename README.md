# CV Maker Agent 🚀

> **AI-Powered Career Document Generator** for EthioLance  
> An intelligent microservice that creates professional CVs and stunning portfolio configurations through conversational AI.

[![Deployment](https://img.shields.io/badge/Deploy-Render-46E3B7?logo=render)](https://render.com)
[![LLM](https://img.shields.io/badge/LLM-Gemini%202.5%20Flash-4285F4?logo=google)](https://ai.google.dev)
[![LaTeX](https://img.shields.io/badge/PDF-LaTeX-008080?logo=latex)](https://www.latex-project.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?logo=fastapi)](https://fastapi.tiangolo.com)

---

## 🌟 Features

### Dual-Mode Generation
- **📄 CV Mode**: Generates professional resumes in LaTeX-compiled PDF format
- **🎨 Portfolio Mode**: Creates JSON configurations for modern web portfolios

### Intelligent Conversations
- **Stateful Agents**: Remembers context across multiple interactions
- **Dynamic Discovery**: Asks targeted questions to gather missing information
- **Iterative Refinement**: Accepts feedback and adjusts outputs in real-time

### Production-Ready
- **Session Management**: Redis-backed persistence for scalability
- **LLM Integration**: Gemini 2.5 Flash with automatic retry logic and rate limiting
- **LaTeX Compilation**: Full TeXLive support for professional PDF generation
- **Health Monitoring**: Built-in health checks for deployment platforms

---

## 🏗️ Architecture

```mermaid
graph LR
    A[Mobile App] -->|HTTPS| B[Backend Gateway]
    B -->|REST| C[CV Maker Agent]
    
    subgraph CV Maker Agent
        C -->|Route| D{Session Type}
        D -->|cv| E[CV Orchestrator]
        D -->|portfolio| F[Portfolio Orchestrator]
        E -->|LLM| G[Gemini 2.5]
        F -->|LLM| G
        E -->|Compile| H[LaTeX Engine]
        E & F -->|Store| I[Redis]
    end
    
    H -->|PDF| J[Storage]
    F -->|JSON| K[Frontend]
```

### State Machine Flow

Both CV and Portfolio agents follow a three-phase workflow:

1. **Discovery** 🔍: Gathers information through conversational questions
2. **Drafting** ✍️: Generates structured output (JSON for CV, JSON for Portfolio)
3. **Refinement** 🎯: Applies user feedback to improve the result

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| **Framework** | FastAPI (Async Python) |
| **AI Orchestration** | LangGraph (State Machines) |
| **LLM Provider** | Google Gemini 2.5 Flash |
| **Session Store** | Redis |
| **PDF Engine** | LaTeX (pdflatex + Jinja2) |
| **Deployment** | Docker + Render |

---

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- Gemini API Key ([Get one here](https://ai.google.dev))

### Local Development

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/cv_maker_agent.git
   cd cv_maker_agent
   ```

2. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env and add your GEMINI_API_KEY
   ```

3. **Start services**
   ```bash
   docker-compose up --build
   ```

4. **Verify health**
   ```bash
   curl http://localhost:8001/health
   # Expected: {"status": "active", "service": "cv_maker_agent"}
   ```

---

## 📡 API Documentation

### Base URL
- **Local**: `http://localhost:8001/api/v1/session`
- **Production**: `https://cv-maker-agent.onrender.com/api/v1/session`

### Endpoints

#### 1. Start Session
**POST** `/start`

Create a new CV or Portfolio generation session.

**Request Body:**
```json
{
  "user_id": "user_123",
  "session_type": "portfolio",
  "profile_context": {
    "full_name": "Jane Doe",
    "email": "jane@example.com",
    "skills": ["Python", "React", "Docker"],
    "experience": [...]
  }
}
```

**Response:**
```json
{
  "session_id": "uuid-here",
  "status": "discovery",
  "created_at": "2026-01-28T08:00:00Z",
  "updated_at": "2026-01-28T08:00:00Z",
  "messages": []
}
```

---

#### 2. Chat with Agent
**POST** `/{session_id}/chat`

Send messages to the active agent.

**Request Body:**
```json
{
  "message": "I want a cyberpunk theme with my EthioLance project highlighted."
}
```

**Response (Portfolio Example):**
```json
{
  "response": "I've drafted your portfolio with the cyberpunk theme. How does it look?",
  "status": "refinement",
  "updated_at": "2026-01-28T08:01:00Z",
  "current_config": {
    "theme": "cyberpunk",
    "category": "developer",
    "headline": "Building the Neo-Aksumite Future",
    "bio": "Passionate developer creating the next generation of digital marketplaces.",
    "projects": [
      {
        "title": "EthioLance",
        "description": "Revolutionary freelancing platform...",
        "tech_stack": ["React", "Node.js", "MongoDB"],
        "featured": true
      }
    ]
  }
}
```

**Response (CV Example):**
```json
{
  "response": "I've generated a draft of your CV. How does it look?",
  "status": "refinement",
  "current_draft": "{...JSON with name, experience, education, skills...}"
}
```

---

#### 3. Get Session State
**GET** `/{session_id}`

Retrieve current session information.

**Response:**
```json
{
  "session_id": "uuid",
  "status": "refinement",
  "created_at": "2026-01-28T08:00:00Z",
  "updated_at": "2026-01-28T08:05:00Z",
  "messages": [
    {"role": "user", "content": "I want a cyberpunk theme"},
    {"role": "assistant", "content": "Great choice! ..."}
  ],
  "current_draft": "..."
}
```

---

## 🧪 Testing

### Run Test Suites
```bash
# Test Portfolio Generation
python tests/test_agent_flow.py

# Test CV Generation
python tests/test_cv_flow.py
```

### Expected Output
```
✅ Service Health: {'status': 'active'}
✅ Session Started: abc-123 (Status: discovery)
🤖 Agent: I've drafted your portfolio with the cyberpunk theme...
📄 JSON Generated: {...}
   Status: refinement
```

---

## 🌐 Deployment

### Deploy to Render (Recommended)

The project includes `render.yaml` for one-click deployment.

1. **Push to GitHub**
   ```bash
   git add .
   git commit -m "Deploy to Render"
   git push origin main
   ```

2. **Create Blueprint in Render**
   - Go to [Render Dashboard](https://dashboard.render.com)
   - Click **New+** → **Blueprint**
   - Connect your GitHub repository
   - Render auto-detects `render.yaml`

3. **Set Environment Variables**
   - `GEMINI_API_KEY` (required)
   - `LLM_PROVIDER=gemini`
   - `SUPABASE_URL`, `SUPABASE_KEY` (optional)

4. **Deploy & Verify**
   ```bash
   curl https://cv-maker-agent.onrender.com/health
   ```

**Full deployment guide**: See [DEPLOYMENT.md](./DEPLOYMENT.md)

---

## 📂 Project Structure

```
cv_maker_agent/
├── src/
│   ├── api/
│   │   ├── routes/
│   │   │   └── session.py          # Main API endpoints
│   │   └── schemas/
│   │       ├── portfolio.py         # Portfolio JSON schema
│   │       └── session.py           # Request/Response models
│   ├── features/
│   │   ├── cv/
│   │   │   ├── orchestrator.py      # CV LangGraph agent
│   │   │   ├── prompts.py           # CV generation prompts
│   │   │   └── templates/
│   │   │       └── jakes_resume.tex.j2
│   │   └── portfolio/
│   │       ├── orchestrator.py      # Portfolio LangGraph agent
│   │       └── prompts.py           # Portfolio prompts
│   ├── services/
│   │   ├── llm_service.py           # Gemini API wrapper
│   │   └── pdf_service.py           # LaTeX → PDF compiler
│   ├── core/
│   │   ├── config.py                # Environment config
│   │   └── memory.py                # Redis session manager
│   └── main.py                      # FastAPI app entry
├── tests/
│   ├── test_agent_flow.py           # Portfolio tests
│   └── test_cv_flow.py              # CV tests
├── Dockerfile                       # Multi-stage build with LaTeX
├── docker-compose.yml               # Local dev stack
├── render.yaml                      # Render Blueprint config
├── requirements.txt                 # Python dependencies
└── README.md                        # You are here!
```

---

## 🔧 Configuration

### Environment Variables

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `LLM_PROVIDER` | AI provider (`gemini`, `openai`, `deepseek`) | Yes | `gemini` |
| `GEMINI_API_KEY` | Google Gemini API key | Yes* | - |
| `OPENAI_API_KEY` | OpenAI API key | Yes* | - |
| `REDIS_URL` | Redis connection string | Yes | `redis://redis:6379/0` |
| `PORT` | Service port | No | `8001` |
| `DATABASE_URL` | PostgreSQL connection (optional) | No | - |
| `SUPABASE_URL` | Supabase project URL | No | - |
| `SUPABASE_KEY` | Supabase anon/service key | No | - |

*At least one LLM provider key is required

---

## 🎯 Usage Examples

### Example 1: Generate a Portfolio

```python
import httpx
import asyncio

async def create_portfolio():
    async with httpx.AsyncClient() as client:
        # Start session
        session = await client.post("http://localhost:8001/api/v1/session/start", json={
            "user_id": "dev_123",
            "session_type": "portfolio",
            "profile_context": {
                "full_name": "Alex Johnson",
                "skills": ["React", "Python", "AWS"]
            }
        })
        session_id = session.json()["session_id"]
        
        # Chat with agent
        chat = await client.post(f"http://localhost:8001/api/v1/session/{session_id}/chat", json={
            "message": "I want a modern minimal theme focusing on my open-source projects."
        })
        
        # Agent may ask follow-up questions or draft immediately
        result = chat.json()
        print(f"Agent: {result['response']}")
        print(f"Status: {result['status']}")
        
        if result.get("current_config"):
            print("Portfolio JSON:", result["current_config"])

asyncio.run(create_portfolio())
```

### Example 2: Generate a CV

```python
async def create_cv():
    async with httpx.AsyncClient() as client:
        session = await client.post("http://localhost:8001/api/v1/session/start", json={
            "user_id": "user_456",
            "session_type": "cv",
            "profile_context": {
                "full_name": "Samuel Jackson",
                "email": "samuel@example.com",
                "experience": [{"title": "Senior Developer", "company": "TechCorp"}]
            }
        })
        session_id = session.json()["session_id"]
        
        # Request draft
        chat = await client.post(f"http://localhost:8001/api/v1/session/{session_id}/chat", json={
            "message": "Please draft my CV highlighting my leadership skills."
        })
        
        result = chat.json()
        if result.get("current_draft"):
            cv_json = json.loads(result["current_draft"])
            print("CV Generated:", cv_json["name"], cv_json["email"])

asyncio.run(create_cv())
```

---

## 🤝 Contributing

We welcome contributions! Here's how:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run tests (`python tests/test_agent_flow.py`)
5. Commit your changes (`git commit -m 'Add amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

### Development Guidelines
- Follow PEP 8 style guide
- Add tests for new features
- Update documentation as needed
- Keep commits atomic and well-described

---

## 📝 License

This project is part of the EthioLance ecosystem.  
© 2026 EthioLance. All rights reserved.

---

## 🆘 Support & Contact

- **Documentation**: [DEPLOYMENT.md](./DEPLOYMENT.md)
- **Issues**: [GitHub Issues](https://github.com/yourusername/cv_maker_agent/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/cv_maker_agent/discussions)

---

## 🙏 Acknowledgments

- **Jake's Resume Template**: LaTeX template inspiration
- **LangGraph**: State machine orchestration framework
- **Google Gemini**: AI language model
- **Render**: Deployment platform

---

**Built with ❤️ for Ethiopian freelancers**
