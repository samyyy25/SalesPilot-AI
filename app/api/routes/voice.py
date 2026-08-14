from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user
from app.db.models import User
from app.schemas.schemas import VoiceCallTurnRequest
from app.agents.voice_call_agent import handle_call_turn, end_call_and_summarize
from app.services.session_store import get_or_create, save

router = APIRouter(prefix="/api/voice", tags=["voice"])


def _find_lead(state, lead_id):
    for lead in state.get("qualified_leads") or state.get("lead_list", []):
        if lead["id"] == lead_id:
            return lead
    return None


@router.post("/turn")
async def voice_turn(payload: VoiceCallTurnRequest, user: User = Depends(get_current_user)):
    """Simulated voice-call turn: send text as if it were transcribed speech."""
    state = get_or_create(payload.session_id)
    lead = _find_lead(state, payload.lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found in this session")

    state = await handle_call_turn(state, lead, payload.message)
    save(payload.session_id, state)
    last_agent_line = next((h["content"] for h in reversed(state["conversation_history"]) if h["role"] == "agent"), "")
    return {
        "agent_reply": last_agent_line,
        "conversation_history": state["conversation_history"],
        "meeting_status": state.get("meeting_status", {}),
    }


@router.post("/end/{session_id}/{lead_id}")
async def end_call(session_id: str, lead_id: str, user: User = Depends(get_current_user)):
    state = get_or_create(session_id)
    lead = _find_lead(state, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found in this session")
    state = await end_call_and_summarize(state, lead)
    save(session_id, state)
    return {"call_summary": state["call_summary"].get(lead_id, "")}
