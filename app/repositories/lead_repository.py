"""
Repository layer: isolates SQLAlchemy queries from agent/business logic.
The demo runs mainly off the in-memory session state (app/services/
session_store.py) for speed, but persists the durable record here so a
real dashboard/reporting layer can query the database directly.
"""
from sqlalchemy.orm import Session

from app.db.models import Lead, LeadScore, CRMRecord


def upsert_lead(db: Session, company_id: str, lead: dict) -> Lead:
    existing = db.query(Lead).filter(Lead.id == lead["id"]).first()
    if existing:
        return existing
    row = Lead(
        id=lead["id"],
        company_id=company_id,
        name=lead.get("name"),
        company_name=lead.get("company_name"),
        email=lead.get("email"),
        phone=lead.get("phone"),
        industry=lead.get("industry"),
        city=lead.get("city"),
        website=lead.get("website"),
        linkedin_url=lead.get("linkedin_url"),
        source=lead.get("source", "manual"),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def save_lead_score(db: Session, lead_id: str, scored: dict) -> LeadScore:
    breakdown = scored.get("score_breakdown", {})
    row = LeadScore(
        lead_id=lead_id,
        company_size_score=breakdown.get("company_size_score", 0),
        industry_match_score=breakdown.get("industry_match_score", 0),
        budget_estimate_score=breakdown.get("budget_estimate_score", 0),
        decision_maker_score=breakdown.get("decision_maker_score", 0),
        buying_intent_score=breakdown.get("buying_intent_score", 0),
        location_match_score=breakdown.get("location_match_score", 0),
        engagement_score=breakdown.get("engagement_score", 0),
        total_score=scored.get("lead_score", 0),
        priority=scored.get("priority", "low"),
    )
    db.add(row)
    db.commit()
    return row


def set_crm_stage(db: Session, lead_id: str, stage: str, notes: str = "") -> CRMRecord:
    row = db.query(CRMRecord).filter(CRMRecord.lead_id == lead_id).first()
    if not row:
        row = CRMRecord(lead_id=lead_id, stage=stage, notes=notes)
        db.add(row)
    else:
        row.stage = stage
        row.notes = notes
    db.commit()
    return row
