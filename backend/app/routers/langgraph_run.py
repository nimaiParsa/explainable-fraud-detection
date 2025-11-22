# backend/app/routers/langgraph_run.py
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, Any
from sqlmodel import Session
from app.db import get_session
from app.langgraph.graph_runner import execute_langgraph


router = APIRouter()


# ------------------ Request Schema ------------------
class RunReq(BaseModel):
    user_id: int
    message: str
    decision_id: Optional[int] = None
    awaiting_execution: Optional[bool] = None


# ------------------ Response Schema ------------------
class RunResp(BaseModel):
    reply: str
    intent: str
    explanation: Optional[str] = None
    confidence: Optional[float] = None
    reasons: Optional[list] = None
    suggested_followups: Optional[list] = None
    llm_raw: Optional[Any] = None
    execute_result: Optional[dict] = None
    execute_pending: Optional[dict] = None
    needs_confirmation: Optional[bool] = None


# ------------------ Route Handler ------------------
@router.post("/langgraph/run", response_model=RunResp)
def run_langgraph(req: RunReq, session: Session = Depends(get_session)):
    try:
        result = execute_langgraph(
            session=session,
            user_id=req.user_id,
            message=req.message,
            decision_id=req.decision_id,
            awaiting_execution=req.awaiting_execution,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return RunResp(**result)
