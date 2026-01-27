from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.api.routes import session, export

app = FastAPI(
    title="EthioLance CV Maker Agent",
    description="Stateful AI Agent for professional CV and Portfolio generation",
    version="0.1.0"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    return {"status": "active", "service": "cv_maker_agent"}

# Include routers
app.include_router(session.router, prefix="/api/v1/session", tags=["Session"])
app.include_router(export.router, prefix="/api/v1/export", tags=["Export"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
