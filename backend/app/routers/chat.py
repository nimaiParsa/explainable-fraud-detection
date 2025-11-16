from fastapi import APIRouter, Depends, HTTPException
from app.schemas import ChatRequest, ChatResponse
from app.db import get_session
from sqlmodel import Session, select
from app.models import Transaction, AuditLog
from app.utils.rag_stub import assemble_context, infer_decision_from_context

router = APIRouter()

@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, session: Session = Depends(get_session)):
    # fetch transaction
    txn = None
    if request.txn_id:
        txn = session.exec(select(Transaction).where(Transaction.id == request.txn_id)).first()
    txn_payload = txn.raw_payload if txn else {"amount": None, "merchant": None}

    context = assemble_context(txn_payload)
    action, decision = infer_decision_from_context(context)

    # create audit log
    log = AuditLog(
        txn_id=request.txn_id,
        actor=f"user:{request.user_id}",
        action=action,
        model_name="rag-stub-v0",
        prompt=context,
        raw_response=decision
    )
    session.add(log)
    session.commit()

    reply = f"Assistant recommends: {action} (confidence {decision['confidence']})"
    return ChatResponse(reply=reply, decision=decision)
