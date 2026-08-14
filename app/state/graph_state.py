"""
The single shared state that flows through every LangGraph agent.

Rule: an agent only ever reads/writes the fields it owns (see the
comment above each field). Agents never call each other directly —
LangGraph's graph edges are the only thing that decides what runs next.
"""
from typing import TypedDict, List, Dict, Any, Optional


class SalesGraphState(TypedDict, total=False):
    # --- identity / routing ---
    session_id: str
    company_id: Optional[str]
    current_agent: str
    next_agent: str
    errors: List[str]
    metadata: Dict[str, Any]

    # --- owned by Company Onboarding Agent ---
    company_profile: Dict[str, Any]
    company_context: str
    knowledge_base: List[Dict[str, Any]]
    onboarding_messages: List[Dict[str, str]]     # running chat transcript
    onboarding_complete: bool

    # --- owned by Lead Generation Agent ---
    lead_list: List[Dict[str, Any]]

    # --- owned by Lead Qualification Agent ---
    qualified_leads: List[Dict[str, Any]]

    # --- owned by Research Agent ---
    research_data: Dict[str, Any]      # keyed by lead_id

    # --- owned by Sales Pitch Agent ---
    sales_material: Dict[str, Any]     # keyed by lead_id

    # --- owned by Voice Call Agent ---
    conversation_history: List[Dict[str, Any]]
    meeting_status: Dict[str, Any]
    call_summary: Dict[str, Any]

    # --- owned by WhatsApp Agent ---
    whatsapp_history: List[Dict[str, Any]]

    # --- owned by CRM Agent ---
    crm_state: Dict[str, Any]          # keyed by lead_id -> stage

    # --- owned by Analytics Agent ---
    analytics: Dict[str, Any]


def new_state(session_id: str, company_id: Optional[str] = None) -> SalesGraphState:
    """Factory for a fresh, empty graph state."""
    return SalesGraphState(
        session_id=session_id,
        company_id=company_id,
        current_agent="",
        next_agent="onboarding",
        errors=[],
        metadata={},
        company_profile={},
        company_context="",
        knowledge_base=[],
        onboarding_messages=[],
        onboarding_complete=False,
        lead_list=[],
        qualified_leads=[],
        research_data={},
        sales_material={},
        conversation_history=[],
        meeting_status={},
        call_summary={},
        whatsapp_history=[],
        crm_state={},
        analytics={},
    )
