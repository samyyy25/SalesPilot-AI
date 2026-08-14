"""
3. Lead Qualification Agent
Purpose: evaluate every lead against the company's ideal customer
profile and produce a weighted Lead Score + priority.

Owns: qualified_leads
"""
import json

from app.state.graph_state import SalesGraphState
from app.services.ai_provider import ai_provider
from app.prompts.agent_prompts import LEAD_QUALIFICATION_SYSTEM_PROMPT

WEIGHTS = {
    "company_size_score": 0.15,
    "industry_match_score": 0.20,
    "budget_estimate_score": 0.20,
    "decision_maker_score": 0.15,
    "buying_intent_score": 0.15,
    "location_match_score": 0.10,
    "engagement_score": 0.05,
}


def _priority_for(total: float) -> str:
    if total >= 7.5:
        return "high"
    if total >= 5:
        return "medium"
    return "low"


async def qualify_lead(lead: dict, company_context: str) -> dict:
    prompt = (
        f"Company (seller) context:\n{company_context}\n\n"
        f"Lead:\n{json.dumps(lead)}\n\nScore this lead."
    )
    raw = await ai_provider.generate(LEAD_QUALIFICATION_SYSTEM_PROMPT, prompt, json_mode=True)
    try:
        scores = json.loads(raw)
    except json.JSONDecodeError:
        scores = {k: 5 for k in WEIGHTS}

    total = sum(float(scores.get(k, 0)) * w for k, w in WEIGHTS.items())
    return {
        **lead,
        "lead_score": round(total, 2),
        "score_breakdown": scores,
        "priority": _priority_for(total),
    }


async def run_lead_qualification(state: SalesGraphState) -> SalesGraphState:
    state["current_agent"] = "lead_qualification"
    company_context = state.get("company_context", "")
    qualified = []
    for lead in state.get("lead_list", []):
        qualified.append(await qualify_lead(lead, company_context))

    qualified.sort(key=lambda l: l["lead_score"], reverse=True)
    state["qualified_leads"] = qualified
    state["next_agent"] = "research"
    return state
