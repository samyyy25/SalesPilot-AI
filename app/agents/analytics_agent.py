"""
9. Analytics Agent
Purpose: turn everything the other agents produced into dashboard-ready
metrics and a short natural-language summary.

Owns: analytics
"""
from app.state.graph_state import SalesGraphState
from app.services.ai_provider import ai_provider
from app.prompts.agent_prompts import ANALYTICS_SYSTEM_PROMPT


def _count_stage(crm_state: dict, stage: str) -> int:
    return sum(1 for v in crm_state.values() if v.get("stage") == stage)


async def run_analytics(state: SalesGraphState) -> SalesGraphState:
    state["current_agent"] = "analytics"
    leads = state.get("lead_list", [])
    qualified = state.get("qualified_leads", [])
    crm_state = state.get("crm_state", {})
    whatsapp_history = state.get("whatsapp_history", [])
    conversation_history = state.get("conversation_history", [])
    meeting_status = state.get("meeting_status", {})

    won = _count_stage(crm_state, "won")
    total = max(len(leads), 1)

    metrics = {
        "total_leads": len(leads),
        "qualified_leads": len(qualified),
        "calls_made": 1 if conversation_history else 0,
        "emails_sent": sum(1 for lid in state.get("sales_material", {})),
        "whatsapp_messages_sent": len(whatsapp_history),
        "meetings_booked": sum(1 for v in meeting_status.values() if v == "meeting_booked"),
        "deals_won": won,
        "conversion_rate": round(won / total * 100, 1),
        "pipeline_by_stage": {
            stage: _count_stage(crm_state, stage)
            for stage in ["new_lead", "qualified", "contacted", "interested",
                          "meeting_booked", "proposal_sent", "won", "lost"]
        },
    }

    summary = await ai_provider.generate(ANALYTICS_SYSTEM_PROMPT, str(metrics))
    metrics["summary"] = summary

    state["analytics"] = metrics
    state["next_agent"] = "done"
    return state
