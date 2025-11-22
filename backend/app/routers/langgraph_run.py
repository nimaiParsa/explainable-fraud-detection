# backend/app/routers/langgraph_run.py
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, Any, List
from datetime import datetime
from sqlmodel import Session
from app.db import get_session
from app.langgraph.graph_runner import execute_langgraph


router = APIRouter()


# ------------------ Message Schema ------------------
class Message(BaseModel):
    role: str  # "user" or "assistant" or "system"
    content: str
    timestamp: Optional[datetime] = None


# ------------------ Request Schema ------------------
class RunReq(BaseModel):
    user_id: int
    message: str
    decision_id: Optional[int] = None
    awaiting_execution: Optional[bool] = None
    history: Optional[List[Message]] = None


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
        # Convert Pydantic Message objects to dicts
        history_dicts = [msg.model_dump() for msg in req.history] if req.history else None
        
        # If awaiting execution but no decision_id provided, try to extract from history
        decision_id = req.decision_id
        if req.awaiting_execution and not decision_id and history_dicts:
            # Look for decision_id in last execute_pending message
            import re
            for item in reversed(history_dicts):
                content = str(item.get("content", ""))
                match = re.search(r"Decision ID:\s*(\d+)", content)
                if match:
                    decision_id = int(match.group(1))
                    break
        
        result = execute_langgraph(
            session=session,
            user_id=req.user_id,
            message=req.message,
            decision_id=decision_id,
            awaiting_execution=req.awaiting_execution,
            history=history_dicts,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return RunResp(**result)
