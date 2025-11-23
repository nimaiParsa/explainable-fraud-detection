from fastapi import APIRouter, Depends, HTTPException
from app.schemas import TransactionCreate, TransactionResponse
from app.db import get_session
from sqlmodel import Session, select
from app.models import Transaction, User
from app.auth import get_current_user, require_roles
from typing import List
from app.utils.pipeline import run_pipeline_for_txn

router = APIRouter()

@router.post("/transactions", response_model=TransactionResponse)
def create_transaction(
    transaction: TransactionCreate, 
    session: Session = Depends(get_session),
    current_user: User = Depends(require_roles(["user", "admin", "analyst"]))
):
    """Create a new transaction (requires authentication)"""
    # Verify account user exists
    user = session.get(User, transaction.account_id)
    if not user:
        raise HTTPException(status_code=404, detail="Account user not found")
    
    # Build raw_payload if not provided
    if transaction.raw_payload is None:
        transaction.raw_payload = {
            "transaction_amount": transaction.transaction_amount,
            "merchant_id": transaction.merchant_id,
            "channel": transaction.channel
        }
    
    # Create transaction with new schema
    db_transaction = Transaction(
        account_id=transaction.account_id,
        transaction_amount=transaction.transaction_amount,
        transaction_type=transaction.transaction_type,
        location=transaction.location,
        device_id=transaction.device_id,
        ip_address=transaction.ip_address,
        merchant_id=transaction.merchant_id,
        channel=transaction.channel,
        transaction_duration=transaction.transaction_duration,
        raw_payload=transaction.raw_payload
    )
    
    session.add(db_transaction)
    session.commit()
    session.refresh(db_transaction)
    
    # Run the fraud detection pipeline
    decision = run_pipeline_for_txn(db_transaction, session)
    if db_transaction.raw_payload is None:
        db_transaction.raw_payload = {}
    db_transaction.raw_payload["fraud_decision"] = decision
    
    # Save updated transaction with fraud decision
    session.add(db_transaction)
    session.commit()
    session.refresh(db_transaction)
    
    return db_transaction

@router.get("/transactions", response_model=List[TransactionResponse])
def list_transactions(
    account_id: int = None, 
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """List all transactions (requires authentication)"""
    query = select(Transaction)
    
    # Non-admin users can only see their own transactions
    if current_user.role not in ["admin", "analyst"]:
        query = query.where(Transaction.account_id == current_user.id)
    elif account_id:
        query = query.where(Transaction.account_id == account_id)
    
    transactions = session.exec(query).all()
    return transactions

@router.get("/transactions/{transaction_id}", response_model=TransactionResponse)
def get_transaction(
    transaction_id: int, 
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """Get a specific transaction by ID (requires authentication)"""
    transaction = session.get(Transaction, transaction_id)
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    # Non-admin users can only see their own transactions
    if current_user.role not in ["admin", "analyst"] and transaction.account_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view this transaction")
    
    return transaction
