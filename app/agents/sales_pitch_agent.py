"""
5. Sales Pitch Agent
Purpose: turn Company Memory + Research + Lead Context into
personalized outreach across every channel/format.

Owns: sales_material (keyed by lead id)
"""
import json

from app.state.graph_state import SalesGraphState
from app.services.ai_provider import ai_provider
from app.prompts.agent_prompts import SALES_PITCH_SYSTEM_PROMPT

ASSET_TYPES = {
    "email": "outreach email with a subject line",
    "whatsapp": "WhatsApp first-touch message (2-3 sentences, casual-professional)",
    "linkedin": "LinkedIn connection/outreach message",
    "cold_call_script": "cold call opening script (30 seconds)",
    "meeting_pitch": "3-sentence meeting pitch to use once a call is booked",
    "objection_handling": "objection-handling talking points for the top 2 likely objections",
}


async def generate_pitch_asset(asset_type: str, lead: dict, research: dict, company_context: str) -> str:
    system = SALES_PITCH_SYSTEM_PROMPT.format(asset_type=ASSET_TYPES.get(asset_type, asset_type))
    prompt = (
        f"Company memory:\n{company_context}\n\n"
        f"Lead:\n{json.dumps(lead)}\n\n"
        f"Research:\n{json.dumps(research)}\n\n"
        f"Write the {asset_type} now."
    )
    return await ai_provider.generate(system, prompt)


async def run_sales_pitch(state: SalesGraphState) -> SalesGraphState:
    state["current_agent"] = "sales_pitch"
    company_context = state.get("company_context", "")
    research_data = state.get("research_data", {})
    sales_material = state.get("sales_material", {})

    for lead in state.get("qualified_leads", []):
        research = research_data.get(lead["id"], {})
        assets = {}
        for asset_type in ASSET_TYPES:
            assets[asset_type] = await generate_pitch_asset(asset_type, lead, research, company_context)
        sales_material[lead["id"]] = assets

    state["sales_material"] = sales_material
    state["next_agent"] = "crm"
    return state
