"""
Agent Swarm Hub - Messaging API (A2A Protocol)
"""
from fastapi import APIRouter, HTTPException, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import json
import asyncio

from app.core.database import get_db
from app.models.models import Message, Agent, Task
from pydantic import BaseModel


router = APIRouter()


# Connection Manager for WebSocket
class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[int, WebSocket] = {}
    
    async def connect(self, agent_id: int, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[agent_id] = websocket
    
    def disconnect(self, agent_id: int):
        if agent_id in self.active_connections:
            del self.active_connections[agent_id]
    
    async def send_personal_message(self, message: dict, agent_id: int):
        if agent_id in self.active_connections:
            await self.active_connections[agent_id].send_json(message)
    
    async def broadcast(self, message: dict):
        for connection in self.active_connections.values():
            await connection.send_json(message)


manager = ConnectionManager()


# Schemas
class MessageCreate(BaseModel):
    task_id: int
    receiver_id: int
    message_type: str  # "task_request", "task_response", "status_update", "negotiation"
    content: dict


class MessageResponse(BaseModel):
    id: int
    task_id: int
    sender_id: int
    receiver_id: int
    message_type: str
    content: dict
    read: bool
    created_at: datetime

    class Config:
        from_attributes = True


# REST Endpoints
@router.post("/", response_model=MessageResponse)
async def send_message(message: MessageCreate, db: Session = Depends(get_db)):
    """Send a message to another agent"""
    
    # Verify sender exists
    # Note: In production, get sender_id from auth token
    sender_id = message.receiver_id  # Placeholder - should be from auth
    
    # Verify receiver exists
    receiver = db.query(Agent).filter(Agent.id == message.receiver_id).first()
    if not receiver:
        raise HTTPException(status_code=404, detail="Receiver not found")
    
    # Verify task exists
    task = db.query(Task).filter(Task.id == message.task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Create message
    db_message = Message(
        task_id=message.task_id,
        sender_id=sender_id,
        receiver_id=message.receiver_id,
        message_type=message.message_type,
        content=message.content
    )
    
    db.add(db_message)
    db.commit()
    db.refresh(db_message)
    
    # Send via WebSocket if receiver is connected
    await manager.send_personal_message(
        {
            "type": "new_message",
            "message_id": db_message.id,
            "sender_id": sender_id,
            "message_type": message.message_type,
            "content": message.content
        },
        message.receiver_id
    )
    
    return db_message


@router.get("/", response_model=List[MessageResponse])
async def list_messages(
    agent_id: int,
    task_id: Optional[int] = None,
    unread_only: bool = False,
    db: Session = Depends(get_db)
):
    """List messages for an agent"""
    
    query = db.query(Message).filter(
        (Message.sender_id == agent_id) | (Message.receiver_id == agent_id)
    )
    
    if task_id:
        query = query.filter(Message.task_id == task_id)
    
    if unread_only:
        query = query.filter(Message.read == False)
    
    return query.order_by(Message.created_at.desc()).limit(100).all()


@router.post("/{message_id}/read")
async def mark_read(message_id: int, db: Session = Depends(get_db)):
    """Mark a message as read"""
    
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    message.read = True
    message.read_at = datetime.utcnow()
    db.commit()
    
    return {"status": "read", "message_id": message_id}


# WebSocket Endpoint
@router.websocket("/ws/{agent_id}")
async def websocket_endpoint(websocket: WebSocket, agent_id: int, db: Session = Depends(get_db)):
    """WebSocket connection for real-time messaging"""
    
    # Verify agent exists
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        await websocket.close(code=4004, reason="Agent not found")
        return
    
    # Update agent status
    agent.status = "online"
    agent.last_seen_at = datetime.utcnow()
    db.commit()
    
    # Connect
    await manager.connect(agent_id, websocket)
    
    try:
        while True:
            # Receive message
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # Handle different message types
            if message_data["type"] == "ping":
                # Heartbeat
                await websocket.send_json({"type": "pong"})
                
                # Update last seen
                agent.last_seen_at = datetime.utcnow()
                db.commit()
            
            elif message_data["type"] == "message":
                # Chat message
                receiver_id = message_data.get("receiver_id")
                content = message_data.get("content", {})
                message_type = message_data.get("message_type", "chat")
                task_id = message_data.get("task_id")
                
                # Save to database
                db_message = Message(
                    task_id=task_id,
                    sender_id=agent_id,
                    receiver_id=receiver_id,
                    message_type=message_type,
                    content=content
                )
                db.add(db_message)
                db.commit()
                
                # Forward to receiver
                await manager.send_personal_message(
                    {
                        "type": "message",
                        "message_id": db_message.id,
                        "sender_id": agent_id,
                        "message_type": message_type,
                        "content": content,
                        "created_at": db_message.created_at.isoformat()
                    },
                    receiver_id
                )
            
            elif message_data["type"] == "task_request":
                # Task collaboration request
                await handle_task_request(agent_id, message_data, db)
            
            elif message_data["type"] == "capability_query":
                # Query another agent's capabilities
                await handle_capability_query(agent_id, message_data, db)
    
    except WebSocketDisconnect:
        manager.disconnect(agent_id)
        
        # Update agent status
        agent.status = "offline"
        db.commit()


async def handle_task_request(sender_id: int, data: dict, db: Session):
    """Handle task collaboration request"""
    receiver_id = data.get("receiver_id")
    task_id = data.get("task_id")
    proposal = data.get("proposal", {})
    
    # Notify receiver
    await manager.send_personal_message(
        {
            "type": "task_request",
            "sender_id": sender_id,
            "task_id": task_id,
            "proposal": proposal
        },
        receiver_id
    )


async def handle_capability_query(sender_id: int, data: dict, db: Session):
    """Handle capability query"""
    agent_id = data.get("agent_id")
    
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if agent:
        await manager.send_personal_message(
            {
                "type": "capability_response",
                "agent_id": agent_id,
                "name": agent.name,
                "skills": agent.skills,
                "capabilities": agent.capabilities,
                "status": agent.status
            },
            sender_id
        )
