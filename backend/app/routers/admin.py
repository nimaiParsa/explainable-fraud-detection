from fastapi import APIRouter, Depends, HTTPException
from app.db import get_session
from sqlmodel import select
from app.models import AuditLog, Transaction, User
from typing import Optional
from app.auth import require_roles, get_current_user
from app.schemas import OverwriteRequest, OverwriteResponse
from app.utils.pipeline import execute_action

router = APIRouter()

@router.get("/admin/flags")
def list_flagged(session=Depends(get_session)):
    # simple query: return latest audit entries where action not PASS
    q = select(AuditLog).where(AuditLog.action != "PASS").order_by(AuditLog.created_at.desc()).limit(50)
    items = session.exec(q).all()
    return items

@router.get("/admin/audit-logs")
def list_audit_logs(
    txn_id: Optional[int] = None,
    actor: Optional[str] = None,
    limit: int = 50,
    session=Depends(get_session)
):
    """Get audit logs with optional filters"""
    q = select(AuditLog)
    if txn_id:
        q = q.where(AuditLog.txn_id == txn_id)
    if actor:
        q = q.where(AuditLog.actor == actor)
    q = q.order_by(AuditLog.created_at.desc()).limit(limit)
    items = session.exec(q).all()
    return items

@router.get("/audit-logs/my-transactions")
def list_my_transaction_audit_logs(
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    session=Depends(get_session)
):
    """Get audit logs for transactions belonging to the current user's account"""
    # First, get all transaction IDs for this user
    user_txn_query = select(Transaction.id).where(Transaction.account_id == current_user.id)
    user_txn_ids = list(session.exec(user_txn_query).all())
    
    # Then get audit logs for those transactions
    if not user_txn_ids:
        return []
    
    q = select(AuditLog).where(AuditLog.txn_id.in_(user_txn_ids)).order_by(AuditLog.created_at.desc()).limit(limit)
    items = session.exec(q).all()
    return items

@router.get("/admin/tx/{txn_id}")
def get_tx(txn_id: int, session=Depends(get_session)):
    txn = session.get(Transaction, txn_id)
    return txn


@router.post("/admin/tx/{txn_id}/overwrite", response_model=OverwriteResponse)
def overwrite_transaction(
    txn_id: int,
    req: OverwriteRequest,
    session=Depends(get_session),
    current_user = Depends(require_roles(["admin"]))
):
    """Admin endpoint to overwrite an escalated transaction's action/status."""
    txn = session.get(Transaction, txn_id)
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")

    # Allow overwrite only for transactions that are escalated
    if (txn.status or "").upper() != "ESCALATED":
        raise HTTPException(status_code=400, detail="Transaction is not in escalated status")

    allowed = {"PASS", "BLOCK", "CHALLENGE", "ESCALATE_ANALYST"}
    action = (req.action or "").upper()
    if action not in allowed:
        raise HTTPException(status_code=400, detail=f"Invalid action '{req.action}'")

    previous_status = txn.status

    # Execute action which will update transaction status via pipeline.execute_action
    exec_result = execute_action(txn.id, action, session)

    # Record an audit log for admin override
    audit = AuditLog(
        txn_id=txn.id,
        actor=getattr(current_user, "username", "admin"),
        action=action,
        model_name="admin-override",
        explanation=req.note or "Admin overwrite",
        raw_response={"exec_result": exec_result}
    )
    session.add(audit)
    session.commit()
    session.refresh(audit)

    return OverwriteResponse(
        txn_id=txn.id,
        previous_status=previous_status,
        new_status=txn.status,
        action=action,
        audit_id=audit.id
    )
