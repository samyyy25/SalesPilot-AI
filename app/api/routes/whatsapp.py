from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user
from app.db.models import User
from app.schemas.schemas import WhatsAppSendRequest
from app.agents.whatsapp_agent import send_whatsapp_message, MESSAGE_TYPES
from app.services.session_store import get_or_create, save

router = APIRouter(prefix="/api/whatsapp", tags=["whatsapp"])


def _find_lead(state, lead_id):
    for lead in state.get("qualified_leads") or state.get("lead_list", []):
        if lead["id"] == lead_id:
            return lead
    return None


@router.post("/send")
async def send_message(payload: WhatsAppSendRequest, user: User = Depends(get_current_user)):
    state = get_or_create(payload.session_id)
    lead = _find_lead(state, payload.lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found in this session")

    state = await send_whatsapp_message(state, lead, payload.message_type)
    save(payload.session_id, state)
    return {"whatsapp_history": state["whatsapp_history"], "message_types": MESSAGE_TYPES}


@router.get("/{session_id}")
def get_history(session_id: str, user: User = Depends(get_current_user)):
    state = get_or_create(session_id)
    return {"whatsapp_history": state.get("whatsapp_history", [])}
