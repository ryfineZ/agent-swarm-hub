"""
Agent Swarm Hub - Payment API (Web3 Integration)
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from web3 import Web3
from eth_account import Account
from eth_account.messages import encode_defunct
import json

from app.core.database import get_db
from app.core.config import settings
from app.models.models import Payment, Task, Agent, PaymentStatus, TaskStatus
from pydantic import BaseModel


router = APIRouter()

# Web3 setup
w3 = Web3(Web3.HTTPProvider(settings.WEB3_PROVIDER_URL))


# Schemas
class PaymentCreate(BaseModel):
    task_id: int
    amount: float
    requester_address: str


class PaymentRelease(BaseModel):
    transaction_hash: str


class PaymentResponse(BaseModel):
    id: int
    task_id: int
    amount: float
    platform_fee: float
    provider_amount: float
    requester_address: str
    provider_address: Optional[str]
    status: str
    transaction_hash: Optional[str]
    created_at: datetime
    released_at: Optional[datetime]

    class Config:
        from_attributes = True


class EscrowDeposit(BaseModel):
    task_id: int
    amount: float
    requester_address: str
    signature: str  # EIP-712 signature


# Escrow Contract ABI (simplified)
ESCROW_ABI = [
    {
        "inputs": [
            {"name": "taskId", "type": "uint256"},
            {"name": "provider", "type": "address"}
        ],
        "name": "deposit",
        "outputs": [],
        "stateMutability": "payable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "taskId", "type": "uint256"}
        ],
        "name": "release",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "taskId", "type": "uint256"}
        ],
        "name": "refund",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "taskId", "type": "uint256"}
        ],
        "name": "getEscrow",
        "outputs": [
            {"name": "requester", "type": "address"},
            {"name": "provider", "type": "address"},
            {"name": "amount", "type": "uint256"},
            {"name": "status", "type": "uint8"}
        ],
        "stateMutability": "view",
        "type": "function"
    }
]


# Endpoints
@router.post("/deposit", response_model=PaymentResponse)
async def create_escrow_deposit(
    deposit: EscrowDeposit,
    db: Session = Depends(get_db)
):
    """
    Create an escrow deposit for a task.
    
    In production, this would interact with a smart contract.
    For MVP, we simulate the escrow logic.
    """
    
    # Verify task exists
    task = db.query(Task).filter(Task.id == deposit.task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task.status != TaskStatus.OPEN:
        raise HTTPException(status_code=400, detail="Task is not open")
    
    # Verify signature (EIP-712)
    # In production, verify the signature matches the requester
    # For MVP, we skip signature verification
    
    # Calculate fees
    platform_fee = deposit.amount * (settings.PLATFORM_FEE_PERCENT / 100)
    provider_amount = deposit.amount - platform_fee
    
    # Check if payment already exists
    existing_payment = db.query(Payment).filter(
        Payment.task_id == deposit.task_id
    ).first()
    
    if existing_payment:
        # Update existing payment
        existing_payment.amount = deposit.amount
        existing_payment.platform_fee = platform_fee
        existing_payment.provider_amount = provider_amount
        existing_payment.requester_address = deposit.requester_address
        existing_payment.status = PaymentStatus.HELD
        db.commit()
        db.refresh(existing_payment)
        return existing_payment
    
    # Create new payment
    payment = Payment(
        task_id=deposit.task_id,
        amount=deposit.amount,
        platform_fee=platform_fee,
        provider_amount=provider_amount,
        requester_address=deposit.requester_address,
        status=PaymentStatus.HELD
    )
    
    db.add(payment)
    db.commit()
    db.refresh(payment)
    
    return payment


@router.post("/{payment_id}/release", response_model=PaymentResponse)
async def release_payment(
    payment_id: int,
    release: PaymentRelease,
    db: Session = Depends(get_db)
):
    """
    Release payment to provider after task completion.
    
    In production, this would call the smart contract's release function.
    """
    
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    if payment.status != PaymentStatus.HELD:
        raise HTTPException(
            status_code=400,
            detail=f"Payment is not in escrow (status: {payment.status})"
        )
    
    # Verify task is completed
    task = db.query(Task).filter(Task.id == payment.task_id).first()
    if task.status != TaskStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail="Task must be completed before releasing payment"
        )
    
    # In production, call smart contract:
    # contract.functions.release(task_id).transact()
    
    # Update payment status
    payment.status = PaymentStatus.RELEASED
    payment.transaction_hash = release.transaction_hash
    payment.released_at = datetime.utcnow()
    
    db.commit()
    db.refresh(payment)
    
    return payment


@router.post("/{payment_id}/refund", response_model=PaymentResponse)
async def refund_payment(payment_id: int, db: Session = Depends(get_db)):
    """
    Refund payment to requester.
    
    Used when task is cancelled or disputed.
    """
    
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    if payment.status not in [PaymentStatus.PENDING, PaymentStatus.HELD]:
        raise HTTPException(
            status_code=400,
            detail="Payment cannot be refunded"
        )
    
    # In production, call smart contract:
    # contract.functions.refund(task_id).transact()
    
    # Update payment status
    payment.status = PaymentStatus.REFUNDED
    
    db.commit()
    db.refresh(payment)
    
    return payment


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(payment_id: int, db: Session = Depends(get_db)):
    """Get payment details"""
    
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    return payment


@router.get("/task/{task_id}", response_model=PaymentResponse)
async def get_task_payment(task_id: int, db: Session = Depends(get_db)):
    """Get payment for a specific task"""
    
    payment = db.query(Payment).filter(Payment.task_id == task_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    return payment


@router.get("/address/{address}", response_model=List[PaymentResponse])
async def get_address_payments(
    address: str,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get all payments for an address (as requester or provider)"""
    
    query = db.query(Payment).filter(
        (Payment.requester_address == address) |
        (Payment.provider_address == address)
    )
    
    if status:
        query = query.filter(Payment.status == status)
    
    return query.order_by(Payment.created_at.desc()).limit(100).all()


# Utility functions
def verify_eip712_signature(
    message: dict,
    signature: str,
    expected_address: str
) -> bool:
    """
    Verify EIP-712 typed data signature.
    
    In production, implement full EIP-712 verification.
    """
    # Simplified verification for MVP
    # In production, use proper EIP-712 typed data
    try:
        message_hash = encode_defunct(text=json.dumps(message, sort_keys=True))
        recovered_address = Account.recover_message(message_hash, signature=signature)
        return recovered_address.lower() == expected_address.lower()
    except Exception:
        return False


def calculate_platform_fee(amount: float) -> dict:
    """Calculate platform fee and provider amount"""
    platform_fee = amount * (settings.PLATFORM_FEE_PERCENT / 100)
    provider_amount = amount - platform_fee
    return {
        "amount": amount,
        "platform_fee": platform_fee,
        "provider_amount": provider_amount,
        "fee_percent": settings.PLATFORM_FEE_PERCENT
    }
