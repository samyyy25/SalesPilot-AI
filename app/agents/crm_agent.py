"""
8. CRM Agent
Purpose: maintain the customer lifecycle pipeline. Every interaction
from any other agent (pitch sent, call completed, message sent) should
route through here to update stage.

Pipeline: new_lead -> qualified -> contacted -> interested ->
meeting_booked -> proposal_sent -> won | lost

Owns: crm_state
"""
from app.state.graph_state import SalesGraphState

PIPELINE_ORDER = [
    "new_lead", "qualified", "contacted", "interested",
    "meeting_booked", "proposal_sent", "won",
]


def advance_stage(crm_state: dict, lead_id: str, new_stage: str) -> dict:
    crm_state[lead_id] = {"stage": new_stage}
    return crm_state


def run_crm_bootstrap(state: SalesGraphState) -> SalesGraphState:
    """After qualification, seed every qualified lead into the CRM as 'qualified'."""
    state["current_agent"] = "crm"
    crm_state = state.get("crm_state", {})
    for lead in state.get("qualified_leads", []):
        crm_state.setdefault(lead["id"], {"stage": "qualified"})
    state["crm_state"] = crm_state
    state["next_agent"] = "analytics"
    return state


def update_crm_stage(state: SalesGraphState, lead_id: str, stage: str, notes: str = "") -> SalesGraphState:
    crm_state = state.get("crm_state", {})
    crm_state[lead_id] = {"stage": stage, "notes": notes}
    state["crm_state"] = crm_state
    return state
