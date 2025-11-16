from fastapi import APIRouter, Depends
from app.schemas import ConsentUpdate
from app.db import get_session
from sqlmodel import select
from app.models import ConsentProfile

router = APIRouter()

@router.get("/consent/{user_id}")
def get_consent(user_id: int, session=Depends(get_session)):
    cp = session.exec(select(ConsentProfile).where(ConsentProfile.user_id == user_id)).first()
    return cp or {"user_id": user_id, "profile": {}}

@router.post("/consent")
def update_consent(req: ConsentUpdate, session=Depends(get_session)):
    cp = session.exec(select(ConsentProfile).where(ConsentProfile.user_id == req.user_id)).first()
    if not cp:
        cp = ConsentProfile(user_id=req.user_id, profile=req.profile)
        session.add(cp)
    else:
        cp.profile = req.profile
    session.commit()
    return {"status":"ok", "profile": cp.profile}
