from fastapi import APIRouter, Depends

from app.core.security import get_current_user
from app.db.models import User
from app.agents.analytics_agent import run_analytics
from app.services.session_store import get_or_create, save

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/{session_id}")
async def get_analytics(session_id: str, user: User = Depends(get_current_user)):
    state = get_or_create(session_id)
    state = await run_analytics(state)
    save(session_id, state)
    return state["analytics"]
