import csv
import io

from fastapi import APIRouter, Depends, UploadFile, File, Form
from app.core.security import get_current_user
from app.db.models import User
from app.schemas.schemas import LeadImportRequest
from app.agents.lead_generation_agent import run_lead_generation
from app.services.session_store import get_or_create, save

router = APIRouter(prefix="/api/leads", tags=["leads"])


@router.post("/import")
def import_leads(payload: LeadImportRequest, user: User = Depends(get_current_user)):
    state = get_or_create(payload.session_id)
    raw_rows = [lead.model_dump() for lead in payload.leads] if payload.leads else None
    state = run_lead_generation(state, raw_rows=raw_rows if not payload.generate_demo else None,
                                 source="manual" if raw_rows else "demo")
    save(payload.session_id, state)
    return {"lead_list": state["lead_list"], "count": len(state["lead_list"])}


@router.post("/upload-csv")
async def upload_csv(
    session_id: str = Form(...),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
):
    content = (await file.read()).decode("utf-8")
    reader = csv.DictReader(io.StringIO(content))
    raw_rows = [row for row in reader]

    state = get_or_create(session_id)
    state = run_lead_generation(state, raw_rows=raw_rows, source="csv")
    save(session_id, state)
    return {"lead_list": state["lead_list"], "count": len(state["lead_list"])}


@router.get("/{session_id}")
def list_leads(session_id: str, user: User = Depends(get_current_user)):
    state = get_or_create(session_id)
    return {
        "lead_list": state.get("lead_list", []),
        "qualified_leads": state.get("qualified_leads", []),
    }
