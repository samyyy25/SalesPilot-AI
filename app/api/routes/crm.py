from fastapi import APIRouter, Depends

from app.core.security import get_current_user
from app.db.models import User
from app.schemas.schemas import CRMUpdateRequest
from app.agents.crm_agent import update_crm_stage, PIPELINE_ORDER
from app.services.session_store import get_or_create, save

router = APIRouter(prefix="/api/crm", tags=["crm"])


@router.get("/{session_id}")
def get_crm(session_id: str, user: User = Depends(get_current_user)):
    state = get_or_create(session_id)
    return {"crm_state": state.get("crm_state", {}), "stages": PIPELINE_ORDER + ["lost"]}


@router.post("/update")
def update_stage(payload: CRMUpdateRequest, user: User = Depends(get_current_user)):
    state = get_or_create(payload.session_id)
    state = update_crm_stage(state, payload.lead_id, payload.stage, payload.notes or "")
    save(payload.session_id, state)
    return {"crm_state": state["crm_state"]}
