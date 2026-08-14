from fastapi import APIRouter, Depends

from app.core.security import get_current_user
from app.db.models import User
from app.schemas.schemas import RunPipelineRequest
from app.graphs.sales_graph import sales_pipeline
from app.services.session_store import get_or_create, save

router = APIRouter(prefix="/api/pipeline", tags=["pipeline"])


@router.post("/run")
async def run_pipeline(payload: RunPipelineRequest, user: User = Depends(get_current_user)):
    """
    Runs the full LangGraph pipeline for a session:
    lead_generation -> lead_qualification -> research -> sales_pitch
    -> crm_bootstrap -> analytics
    """
    state = get_or_create(payload.session_id)
    result_state = await sales_pipeline.ainvoke(state)
    save(payload.session_id, result_state)
    return {
        "qualified_leads": result_state.get("qualified_leads", []),
        "research_data": result_state.get("research_data", {}),
        "sales_material": result_state.get("sales_material", {}),
        "crm_state": result_state.get("crm_state", {}),
        "analytics": result_state.get("analytics", {}),
    }
