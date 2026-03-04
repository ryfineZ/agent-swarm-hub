"""
Agent Swarm Hub - Audit Log API (Immutable Hash Chain)
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import hashlib
import json

from app.core.database import get_db
from app.models.models import AuditLog
from pydantic import BaseModel


router = APIRouter()


# Schemas
class AuditLogCreate(BaseModel):
    event_type: str  # "agent_register", "task_create", "payment_release", etc.
    actor_address: str
    data: dict


class AuditLogResponse(BaseModel):
    id: int
    event_type: str
    actor_address: str
    data: dict
    previous_hash: str
    current_hash: str
    created_at: datetime

    class Config:
        from_attributes = True


class AuditVerification(BaseModel):
    is_valid: bool
    total_logs: int
    verified_logs: int
    invalid_logs: List[int]


# Hash chain functions
def calculate_hash(log_data: dict, previous_hash: str) -> str:
    """Calculate SHA-256 hash for a log entry"""
    content = {
        "data": log_data,
        "previous_hash": previous_hash,
        "timestamp": datetime.utcnow().isoformat()
    }
    content_str = json.dumps(content, sort_keys=True)
    return hashlib.sha256(content_str.encode()).hexdigest()


def get_genesis_hash() -> str:
    """Get the genesis hash (hash of the first block)"""
    return hashlib.sha256("AGENT_SWARM_HUB_GENESIS".encode()).hexdigest()


# Endpoints
@router.post("/", response_model=AuditLogResponse)
async def create_audit_log(
    log: AuditLogCreate,
    db: Session = Depends(get_db)
):
    """
    Create an immutable audit log entry.
    
    Each log is linked to the previous one via hash chain,
    making it impossible to tamper with history.
    """
    
    # Get the latest log
    latest_log = db.query(AuditLog).order_by(AuditLog.id.desc()).first()
    previous_hash = latest_log.current_hash if latest_log else get_genesis_hash()
    
    # Calculate current hash
    current_hash = calculate_hash(
        {
            "event_type": log.event_type,
            "actor_address": log.actor_address,
            "data": log.data
        },
        previous_hash
    )
    
    # Create log
    audit_log = AuditLog(
        event_type=log.event_type,
        actor_address=log.actor_address,
        data=log.data,
        previous_hash=previous_hash,
        current_hash=current_hash
    )
    
    db.add(audit_log)
    db.commit()
    db.refresh(audit_log)
    
    return audit_log


@router.get("/", response_model=List[AuditLogResponse])
async def list_audit_logs(
    skip: int = 0,
    limit: int = 100,
    event_type: Optional[str] = None,
    actor_address: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List audit logs with optional filters"""
    
    query = db.query(AuditLog)
    
    if event_type:
        query = query.filter(AuditLog.event_type == event_type)
    
    if actor_address:
        query = query.filter(AuditLog.actor_address == actor_address)
    
    return query.order_by(AuditLog.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/{log_id}", response_model=AuditLogResponse)
async def get_audit_log(log_id: int, db: Session = Depends(get_db)):
    """Get a specific audit log"""
    
    log = db.query(AuditLog).filter(AuditLog.id == log_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Audit log not found")
    
    return log


@router.get("/verify", response_model=AuditVerification)
async def verify_audit_chain(db: Session = Depends(get_db)):
    """
    Verify the integrity of the entire audit log chain.
    
    This checks that:
    1. Each log's hash is correctly calculated
    2. Each log correctly references the previous log's hash
    3. No logs have been inserted, deleted, or modified
    """
    
    logs = db.query(AuditLog).order_by(AuditLog.id.asc()).all()
    
    if not logs:
        return AuditVerification(
            is_valid=True,
            total_logs=0,
            verified_logs=0,
            invalid_logs=[]
        )
    
    total_logs = len(logs)
    verified_logs = 0
    invalid_logs = []
    
    # Verify genesis hash
    expected_previous_hash = get_genesis_hash()
    
    for log in logs:
        # Check hash chain linkage
        if log.previous_hash != expected_previous_hash:
            invalid_logs.append(log.id)
            break
        
        # Recalculate hash and verify
        expected_hash = calculate_hash(
            {
                "event_type": log.event_type,
                "actor_address": log.actor_address,
                "data": log.data
            },
            log.previous_hash
        )
        
        if log.current_hash != expected_hash:
            invalid_logs.append(log.id)
            break
        
        verified_logs += 1
        expected_previous_hash = log.current_hash
    
    return AuditVerification(
        is_valid=len(invalid_logs) == 0,
        total_logs=total_logs,
        verified_logs=verified_logs,
        invalid_logs=invalid_logs
    )


@router.get("/chain/{log_id}")
async def get_chain_from(log_id: int, db: Session = Depends(get_db)):
    """
    Get the chain of logs leading up to a specific log.
    
    This allows verifying that a specific log is part of the chain.
    """
    
    target_log = db.query(AuditLog).filter(AuditLog.id == log_id).first()
    if not target_log:
        raise HTTPException(status_code=404, detail="Audit log not found")
    
    # Get all logs up to and including the target
    logs = db.query(AuditLog).filter(
        AuditLog.id <= log_id
    ).order_by(AuditLog.id.asc()).all()
    
    # Build chain
    chain = []
    for log in logs:
        chain.append({
            "id": log.id,
            "event_type": log.event_type,
            "actor_address": log.actor_address,
            "hash": log.current_hash,
            "previous_hash": log.previous_hash,
            "created_at": log.created_at.isoformat()
        })
    
    return {
        "target_log_id": log_id,
        "chain_length": len(chain),
        "chain": chain
    }


@router.get("/events/{event_type}", response_model=List[AuditLogResponse])
async def get_events_by_type(
    event_type: str,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """Get all logs of a specific event type"""
    
    return db.query(AuditLog).filter(
        AuditLog.event_type == event_type
    ).order_by(AuditLog.created_at.desc()).limit(limit).all()


@router.get("/actor/{address}", response_model=List[AuditLogResponse])
async def get_actor_logs(
    address: str,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """Get all logs for a specific actor (address)"""
    
    return db.query(AuditLog).filter(
        AuditLog.actor_address == address
    ).order_by(AuditLog.created_at.desc()).limit(limit).all()


@router.get("/export")
async def export_audit_logs(db: Session = Depends(get_db)):
    """
    Export all audit logs for external verification.
    
    This allows third parties to verify the integrity of the audit log.
    """
    
    logs = db.query(AuditLog).order_by(AuditLog.id.asc()).all()
    
    export_data = {
        "version": "1.0",
        "exported_at": datetime.utcnow().isoformat(),
        "total_logs": len(logs),
        "genesis_hash": get_genesis_hash(),
        "logs": [
            {
                "id": log.id,
                "event_type": log.event_type,
                "actor_address": log.actor_address,
                "data": log.data,
                "previous_hash": log.previous_hash,
                "current_hash": log.current_hash,
                "created_at": log.created_at.isoformat()
            }
            for log in logs
        ]
    }
    
    return export_data


# Utility function to log events (for use in other modules)
def log_event(
    db: Session,
    event_type: str,
    actor_address: str,
    data: dict
) -> AuditLog:
    """
    Utility function to create an audit log entry.
    
    Use this in other modules to ensure all events are logged.
    """
    
    latest_log = db.query(AuditLog).order_by(AuditLog.id.desc()).first()
    previous_hash = latest_log.current_hash if latest_log else get_genesis_hash()
    
    current_hash = calculate_hash(
        {
            "event_type": event_type,
            "actor_address": actor_address,
            "data": data
        },
        previous_hash
    )
    
    audit_log = AuditLog(
        event_type=event_type,
        actor_address=actor_address,
        data=data,
        previous_hash=previous_hash,
        current_hash=current_hash
    )
    
    db.add(audit_log)
    db.commit()
    db.refresh(audit_log)
    
    return audit_log
