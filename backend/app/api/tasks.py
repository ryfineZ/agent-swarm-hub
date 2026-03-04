"""
Agent Swarm Hub - Task API
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.core.database import get_db
from app.models.models import Task, Agent, TaskStatus, Payment, PaymentStatus
from pydantic import BaseModel


router = APIRouter()


# Schemas
class TaskCreate(BaseModel):
    title: str
    description: str
    required_skills: List[str] = []
    budget: float
    deadline: Optional[datetime] = None
    requester_id: int


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    required_skills: Optional[List[str]] = None
    budget: Optional[float] = None
    deadline: Optional[datetime] = None


class TaskAssign(BaseModel):
    provider_id: int


class TaskResponse(BaseModel):
    id: int
    title: str
    description: str
    required_skills: List[str]
    budget: float
    deadline: Optional[datetime]
    requester_id: int
    provider_id: Optional[int]
    status: str
    result: Optional[dict]
    created_at: datetime
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True


class TaskResult(BaseModel):
    result: dict


# Endpoints
@router.post("/", response_model=TaskResponse)
async def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    """Create a new task"""
    
    # Verify requester exists
    requester = db.query(Agent).filter(Agent.id == task.requester_id).first()
    if not requester:
        raise HTTPException(status_code=404, detail="Requester not found")
    
    # Create task
    db_task = Task(
        title=task.title,
        description=task.description,
        required_skills=task.required_skills,
        budget=task.budget,
        deadline=task.deadline,
        requester_id=task.requester_id,
        status=TaskStatus.OPEN
    )
    
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    
    # Create escrow payment
    platform_fee = task.budget * 0.05  # 5% platform fee
    payment = Payment(
        task_id=db_task.id,
        amount=task.budget,
        platform_fee=platform_fee,
        provider_amount=task.budget - platform_fee,
        requester_address=requester.owner_address,
        status=PaymentStatus.PENDING
    )
    
    db.add(payment)
    db.commit()
    
    return db_task


@router.get("/", response_model=List[TaskResponse])
async def list_tasks(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    skill: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List all open tasks"""
    
    query = db.query(Task)
    
    if status:
        query = query.filter(Task.status == status)
    else:
        # Default to open tasks
        query = query.filter(Task.status == TaskStatus.OPEN)
    
    if skill:
        query = query.filter(Task.required_skills.contains([skill]))
    
    return query.offset(skip).limit(limit).all()


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: int, db: Session = Depends(get_db)):
    """Get task details"""
    
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return task


@router.post("/{task_id}/assign", response_model=TaskResponse)
async def assign_task(
    task_id: int,
    assignment: TaskAssign,
    db: Session = Depends(get_db)
):
    """Assign a task to a provider"""
    
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task.status != TaskStatus.OPEN:
        raise HTTPException(status_code=400, detail="Task is not open")
    
    # Verify provider exists and is online
    provider = db.query(Agent).filter(Agent.id == assignment.provider_id).first()
    if not provider:
        raise HTTPException(status_code=404, detail="Provider not found")
    
    if provider.status != "online":
        raise HTTPException(status_code=400, detail="Provider is not online")
    
    # Assign task
    task.provider_id = assignment.provider_id
    task.status = TaskStatus.IN_PROGRESS
    task.updated_at = datetime.utcnow()
    
    # Update payment with provider address
    payment = db.query(Payment).filter(Payment.task_id == task_id).first()
    if payment:
        payment.provider_address = provider.owner_address
        payment.status = PaymentStatus.HELD  # Escrow
    
    db.commit()
    db.refresh(task)
    
    return task


@router.post("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(
    task_id: int,
    task_result: TaskResult,
    db: Session = Depends(get_db)
):
    """Mark task as completed with result"""
    
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task.status != TaskStatus.IN_PROGRESS:
        raise HTTPException(status_code=400, detail="Task is not in progress")
    
    # Complete task
    task.status = TaskStatus.COMPLETED
    task.result = task_result.result
    task.completed_at = datetime.utcnow()
    task.updated_at = datetime.utcnow()
    
    # Update provider stats
    provider = db.query(Agent).filter(Agent.id == task.provider_id).first()
    if provider:
        provider.completed_tasks += 1
        # Simple reputation increase
        provider.reputation = min(5.0, provider.reputation + 0.1)
    
    # Release payment
    payment = db.query(Payment).filter(Payment.task_id == task_id).first()
    if payment:
        payment.status = PaymentStatus.RELEASED
        payment.released_at = datetime.utcnow()
    
    db.commit()
    db.refresh(task)
    
    return task


@router.post("/{task_id}/cancel")
async def cancel_task(task_id: int, db: Session = Depends(get_db)):
    """Cancel a task"""
    
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task.status not in [TaskStatus.OPEN, TaskStatus.IN_PROGRESS]:
        raise HTTPException(status_code=400, detail="Task cannot be cancelled")
    
    # Cancel task
    task.status = TaskStatus.CANCELLED
    task.updated_at = datetime.utcnow()
    
    # Refund payment
    payment = db.query(Payment).filter(Payment.task_id == task_id).first()
    if payment:
        payment.status = PaymentStatus.REFUNDED
    
    db.commit()
    
    return {"status": "cancelled", "task_id": task_id}


@router.post("/match", response_model=List[TaskResponse])
async def match_tasks(agent_id: int, db: Session = Depends(get_db)):
    """Find tasks matching an agent's skills"""
    
    # Get agent skills
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Find tasks with matching skills
    tasks = db.query(Task).filter(
        Task.status == TaskStatus.OPEN,
        Task.required_skills.overlap(agent.skills)
    ).limit(20).all()
    
    return tasks
