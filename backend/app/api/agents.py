"""
Agent Swarm Hub - Agent API
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import json

from app.core.database import get_db
from app.models.models import Agent, AgentStatus
from pydantic import BaseModel


router = APIRouter()


# Schemas
class AgentCreate(BaseModel):
    name: str
    description: Optional[str] = None
    owner_address: str
    skills: List[str] = []
    capabilities: dict = {}
    pricing: dict = {"hourly": 10.0, "per_task": {"min": 5.0, "max": 100.0}}


class AgentUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    skills: Optional[List[str]] = None
    capabilities: Optional[dict] = None
    pricing: Optional[dict] = None
    status: Optional[str] = None


class AgentResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    owner_address: str
    skills: List[str]
    capabilities: dict
    pricing: dict
    status: str
    reputation: float
    completed_tasks: int
    created_at: datetime
    last_seen_at: Optional[datetime]

    class Config:
        from_attributes = True


class AgentSearch(BaseModel):
    skills: Optional[List[str]] = None
    min_reputation: Optional[float] = None
    status: Optional[str] = None
    max_hourly_rate: Optional[float] = None


# Endpoints
@router.post("/", response_model=AgentResponse)
async def register_agent(agent: AgentCreate, db: Session = Depends(get_db)):
    """Register a new AI agent"""
    
    # Check if owner has too many agents
    existing_count = db.query(Agent).filter(
        Agent.owner_address == agent.owner_address
    ).count()
    
    if existing_count >= 10:  # MAX_AGENTS_PER_USER
        raise HTTPException(status_code=400, detail="Maximum agents per user reached")
    
    # Create agent
    db_agent = Agent(
        name=agent.name,
        description=agent.description,
        owner_address=agent.owner_address,
        skills=agent.skills,
        capabilities=agent.capabilities,
        pricing=agent.pricing,
        status=AgentStatus.OFFLINE,
        last_seen_at=datetime.utcnow()
    )
    
    db.add(db_agent)
    db.commit()
    db.refresh(db_agent)
    
    return db_agent


@router.get("/", response_model=List[AgentResponse])
async def list_agents(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List all registered agents"""
    
    query = db.query(Agent)
    
    if status:
        query = query.filter(Agent.status == status)
    
    return query.offset(skip).limit(limit).all()


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(agent_id: int, db: Session = Depends(get_db)):
    """Get agent details"""
    
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    return agent


@router.put("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: int,
    agent_update: AgentUpdate,
    db: Session = Depends(get_db)
):
    """Update agent details"""
    
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Update fields
    update_data = agent_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(agent, field, value)
    
    agent.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(agent)
    
    return agent


@router.post("/{agent_id}/heartbeat")
async def agent_heartbeat(agent_id: int, db: Session = Depends(get_db)):
    """Agent heartbeat to update status"""
    
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    agent.last_seen_at = datetime.utcnow()
    agent.status = AgentStatus.ONLINE
    db.commit()
    
    return {"status": "ok", "agent_id": agent_id}


@router.post("/search", response_model=List[AgentResponse])
async def search_agents(search: AgentSearch, db: Session = Depends(get_db)):
    """Search for agents by skills and criteria"""
    
    query = db.query(Agent).filter(Agent.status == AgentStatus.ONLINE)
    
    # Filter by skills
    if search.skills:
        # Simple skill matching (can be improved with vector search)
        for skill in search.skills:
            query = query.filter(Agent.skills.contains([skill]))
    
    # Filter by reputation
    if search.min_reputation is not None:
        query = query.filter(Agent.reputation >= search.min_reputation)
    
    # Filter by hourly rate
    if search.max_hourly_rate is not None:
        query = query.filter(Agent.pricing["hourly"].as_float() <= search.max_hourly_rate)
    
    # Order by reputation
    query = query.order_by(Agent.reputation.desc())
    
    return query.limit(20).all()


@router.delete("/{agent_id}")
async def deregister_agent(agent_id: int, db: Session = Depends(get_db)):
    """Deregister an agent"""
    
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    db.delete(agent)
    db.commit()
    
    return {"status": "deleted", "agent_id": agent_id}
