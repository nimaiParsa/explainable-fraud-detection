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
    # Verify user exists
    user = session.get(User, transaction.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Build raw_payload if not provided
    if transaction.raw_payload is None:
        transaction.raw_payload = {
            "amount": transaction.amount,
            "merchant": transaction.merchant
        }
    
    # Verify receiver user exists if provided
    if transaction.receiver_user_id is not None:
        receiver_user = session.get(User, transaction.receiver_user_id)
        if not receiver_user:
            raise HTTPException(status_code=404, detail="Receiver user not found")
    
    # Create transaction
    db_transaction = Transaction(
        user_id=transaction.user_id,  # sender/account owner
        receiver_user_id=transaction.receiver_user_id,  # recipient
        amount=transaction.amount,
        merchant=transaction.merchant,
        raw_payload=transaction.raw_payload
    )
    
    session.add(db_transaction)
    session.commit()
    session.refresh(db_transaction)
    
    # Run the fraud detection pipeline
    decision = run_pipeline_for_txn(db_transaction, session)
    db_transaction.raw_payload["fraud_decision"] = decision
    
    # Save updated transaction with fraud decision
    session.add(db_transaction)
    session.commit()
    session.refresh(db_transaction)
    
    return db_transaction

@router.get("/transactions", response_model=List[TransactionResponse])
def list_transactions(
    user_id: int = None, 
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """List all transactions (requires authentication)"""
    query = select(Transaction)
    
    # Non-admin users can only see their own transactions
    if current_user.role not in ["admin", "analyst"]:
        query = query.where(Transaction.user_id == current_user.id)
    elif user_id:
        query = query.where(Transaction.user_id == user_id)
    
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
    if current_user.role not in ["admin", "analyst"] and transaction.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view this transaction")
    
    return transaction
