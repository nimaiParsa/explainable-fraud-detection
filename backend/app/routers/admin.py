from fastapi import APIRouter, Depends
from app.db import get_session
from sqlmodel import select
from app.models import AuditLog, Transaction
from typing import Optional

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

@router.get("/admin/tx/{txn_id}")
def get_tx(txn_id: int, session=Depends(get_session)):
    txn = session.get(Transaction, txn_id)
    return txn
