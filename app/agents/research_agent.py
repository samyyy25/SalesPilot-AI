"""
4. Research Agent
Purpose: research every qualified lead — website, industry, pain
points, competitors, recent news — and produce conversation hooks the
Sales Pitch Agent can use.

Owns: research_data (keyed by lead id)
"""
import json

from app.state.graph_state import SalesGraphState
from app.services.ai_provider import ai_provider
from app.prompts.agent_prompts import RESEARCH_SYSTEM_PROMPT


async def research_lead(lead: dict, company_context: str) -> dict:
    prompt = (
        f"Selling company context:\n{company_context}\n\n"
        f"Lead to research:\n{json.dumps(lead)}\n\n"
        "Produce the research JSON now. If real web data isn't available, reason from "
        "the lead's industry/company profile to produce plausible, useful research."
    )
    raw = await ai_provider.generate(RESEARCH_SYSTEM_PROMPT, prompt, json_mode=True)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"raw": raw}


async def run_research(state: SalesGraphState) -> SalesGraphState:
    state["current_agent"] = "research"
    company_context = state.get("company_context", "")
    research_data = state.get("research_data", {})

    for lead in state.get("qualified_leads", []):
        research_data[lead["id"]] = await research_lead(lead, company_context)

    state["research_data"] = research_data
    state["next_agent"] = "sales_pitch"
    return state
