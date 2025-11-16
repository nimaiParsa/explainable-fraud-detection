from fastapi import APIRouter, Depends
from app.schemas import AuditEntry
from app.db import get_session
from app.models import AuditLog

router = APIRouter()

@router.post("/execute")
def execute(entry: AuditEntry, session=Depends(get_session)):
    # In a real system, authorize, check consent, require human approval for BLOCK actions, push to queue
    log = AuditLog(
        txn_id=entry.txn_id,
        actor=entry.actor,
        action=entry.action,
        model_name=entry.model_name,
        prompt=entry.prompt,
        raw_response=entry.raw_response
    )
    session.add(log)
    session.commit()
    return {"status":"queued", "entry_id": log.id}
