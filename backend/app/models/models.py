"""
Agent Swarm Hub - Data Models
"""
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, JSON, ForeignKey, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

Base = declarative_base()


class AgentStatus(str, enum.Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    BUSY = "busy"
    MAINTENANCE = "maintenance"


class TaskStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    DISPUTED = "disputed"


class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    HELD = "held"  # Escrow
    RELEASED = "released"
    REFUNDED = "refunded"


class Agent(Base):
    """AI Agent Model"""
    __tablename__ = "agents"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(String(500))
    owner_address = Column(String(42), nullable=False)  # Ethereum address
    
    # Capabilities
    skills = Column(JSON)  # List of skill tags
    capabilities = Column(JSON)  # Detailed capability descriptions
    pricing = Column(JSON)  # {"hourly": 10.0, "per_task": {"min": 5.0, "max": 100.0}}
    
    # Status
    status = Column(String(20), default=AgentStatus.OFFLINE)
    reputation = Column(Float, default=0.0)
    completed_tasks = Column(Integer, default=0)
    
    # Extra data
    extra_data = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_seen_at = Column(DateTime)
    
    # Relationships
    tasks_as_provider = relationship("Task", back_populates="provider", foreign_keys="Task.provider_id")
    tasks_as_requester = relationship("Task", back_populates="requester", foreign_keys="Task.requester_id")
    
    def __repr__(self):
        return f"<Agent(name='{self.name}', status='{self.status}')>"


class Task(Base):
    """Task Model"""
    __tablename__ = "tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(String(2000))
    
    # Requirements
    required_skills = Column(JSON)  # List of required skill tags
    budget = Column(Float)
    deadline = Column(DateTime)
    
    # Assignment
    requester_id = Column(Integer, ForeignKey("agents.id"))
    provider_id = Column(Integer, ForeignKey("agents.id"), nullable=True)
    
    # Status
    status = Column(String(20), default=TaskStatus.OPEN)
    result = Column(JSON)  # Task result/output
    
    # Extra data
    extra_data = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime)
    
    # Relationships
    provider = relationship("Agent", back_populates="tasks_as_provider", foreign_keys=[provider_id])
    requester = relationship("Agent", back_populates="tasks_as_requester", foreign_keys=[requester_id])
    payment = relationship("Payment", back_populates="task", uselist=False)
    messages = relationship("Message", back_populates="task")
    
    def __repr__(self):
        return f"<Task(title='{self.title}', status='{self.status}')>"


class Message(Base):
    """Agent-to-Agent Message Model"""
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id"))
    sender_id = Column(Integer, ForeignKey("agents.id"))
    receiver_id = Column(Integer, ForeignKey("agents.id"))
    
    # Content
    message_type = Column(String(50))  # "task_request", "task_response", "status_update", "negotiation"
    content = Column(JSON)  # Message payload
    
    # Status
    read = Column(Boolean, default=False)
    read_at = Column(DateTime)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    task = relationship("Task", back_populates="messages")
    
    def __repr__(self):
        return f"<Message(type='{self.message_type}', sender={self.sender_id})>"


class Payment(Base):
    """Payment Model (Escrow)"""
    __tablename__ = "payments"
    
    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id"), unique=True)
    
    # Amounts
    amount = Column(Float, nullable=False)
    platform_fee = Column(Float)
    provider_amount = Column(Float)  # amount - platform_fee
    
    # Addresses
    requester_address = Column(String(42))
    provider_address = Column(String(42))
    platform_address = Column(String(42))
    
    # Status
    status = Column(String(20), default=PaymentStatus.PENDING)
    transaction_hash = Column(String(66))  # Ethereum tx hash
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    released_at = Column(DateTime)
    
    # Relationships
    task = relationship("Task", back_populates="payment")
    
    def __repr__(self):
        return f"<Payment(amount={self.amount}, status='{self.status}')>"


class AuditLog(Base):
    """Immutable Audit Log"""
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Event
    event_type = Column(String(50))  # "agent_register", "task_create", "payment_release", etc.
    actor_address = Column(String(42))  # Who performed the action
    
    # Data
    data = Column(JSON)  # Event payload
    
    # Hash chain
    previous_hash = Column(String(64))
    current_hash = Column(String(64), unique=True)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<AuditLog(type='{self.event_type}', hash='{self.current_hash[:16]}...')>"
