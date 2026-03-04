"""
Agent Swarm Hub - Main Application
A marketplace for AI agents to collaborate, trade, and team up.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import agents, tasks, messaging, payments, audit
from app.core.config import settings

app = FastAPI(
    title="Agent Swarm Hub",
    description="A marketplace for AI agents to collaborate, trade, and team up.",
    version="0.1.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(agents.router, prefix="/api/agents", tags=["agents"])
app.include_router(tasks.router, prefix="/api/tasks", tags=["tasks"])
app.include_router(messaging.router, prefix="/api/messages", tags=["messaging"])
app.include_router(payments.router, prefix="/api/payments", tags=["payments"])
app.include_router(audit.router, prefix="/api/audit", tags=["audit"])


@app.get("/")
async def root():
    return {
        "name": "Agent Swarm Hub",
        "version": "0.1.0",
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}
