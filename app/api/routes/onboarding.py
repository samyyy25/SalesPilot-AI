from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import User, Company
from app.core.security import get_current_user
from app.schemas.schemas import OnboardingChatRequest, OnboardingChatResponse
from app.agents.onboarding_agent import run_onboarding_turn
from app.services.session_store import get_or_create, save

router = APIRouter(prefix="/api/onboarding", tags=["onboarding"])


@router.post("/chat", response_model=OnboardingChatResponse)
async def onboarding_chat(
    payload: OnboardingChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    state = get_or_create(payload.session_id)
    state = await run_onboarding_turn(state, payload.message)
    save(payload.session_id, state)

    if state.get("onboarding_complete"):
        profile = state["company_profile"]
        company = db.query(Company).filter(Company.owner_id == user.id).first()
        if not company:
            company = Company(owner_id=user.id)
            db.add(company)
        company.name = profile.get("company_name")
        company.description = profile.get("description")
        company.industry = ", ".join(profile.get("industries", []) or [])
        company.location = profile.get("location")
        company.pricing = profile.get("pricing")
        company.target_audience = profile.get("target_audience")
        company.differentiators = profile.get("differentiators")
        company.onboarding_complete = True
        company.profile_json = profile
        db.commit()
        db.refresh(company)
        state["company_id"] = company.id
        save(payload.session_id, state)

    last_reply = state["onboarding_messages"][-1]["content"] if state.get("onboarding_messages") else ""
    return OnboardingChatResponse(
        session_id=payload.session_id,
        reply=last_reply,
        onboarding_complete=state.get("onboarding_complete", False),
        company_profile=state.get("company_profile") if state.get("onboarding_complete") else None,
    )
