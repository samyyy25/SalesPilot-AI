"""
LangGraph orchestration.

This is the ONLY place that decides what runs after what. Agents never
call each other directly — they read/write the shared SalesGraphState
and this graph's edges route execution.

Main pipeline (linear, run on demand from the API):
  lead_generation -> lead_qualification -> research -> sales_pitch
  -> crm_bootstrap -> analytics -> END

Onboarding is interactive (one turn per user message) so it is driven
turn-by-turn from the API rather than as a node in the linear graph —
see app/agents/onboarding_agent.run_onboarding_turn.

Voice and WhatsApp are event-driven (triggered per lead, per call/
message) so they're compiled as their own small graphs sharing the same
state schema, and are invoked from the voice/whatsapp API routes.
"""
from langgraph.graph import StateGraph, END

from app.state.graph_state import SalesGraphState
from app.agents.lead_generation_agent import run_lead_generation
from app.agents.lead_qualification_agent import run_lead_qualification
from app.agents.research_agent import run_research
from app.agents.sales_pitch_agent import run_sales_pitch
from app.agents.crm_agent import run_crm_bootstrap
from app.agents.analytics_agent import run_analytics


def _node_lead_generation(state: SalesGraphState) -> SalesGraphState:
    return run_lead_generation(state)


async def _node_lead_qualification(state: SalesGraphState) -> SalesGraphState:
    return await run_lead_qualification(state)


async def _node_research(state: SalesGraphState) -> SalesGraphState:
    return await run_research(state)


async def _node_sales_pitch(state: SalesGraphState) -> SalesGraphState:
    return await run_sales_pitch(state)


def _node_crm_bootstrap(state: SalesGraphState) -> SalesGraphState:
    return run_crm_bootstrap(state)


async def _node_analytics(state: SalesGraphState) -> SalesGraphState:
    return await run_analytics(state)


def build_sales_pipeline():
    graph = StateGraph(SalesGraphState)

    graph.add_node("lead_generation", _node_lead_generation)
    graph.add_node("lead_qualification", _node_lead_qualification)
    graph.add_node("research", _node_research)
    graph.add_node("sales_pitch", _node_sales_pitch)
    graph.add_node("crm_bootstrap", _node_crm_bootstrap)
    graph.add_node("analytics_agent", _node_analytics)

    graph.set_entry_point("lead_generation")
    graph.add_edge("lead_generation", "lead_qualification")
    graph.add_edge("lead_qualification", "research")
    graph.add_edge("research", "sales_pitch")
    graph.add_edge("sales_pitch", "crm_bootstrap")
    graph.add_edge("crm_bootstrap", "analytics_agent")
    graph.add_edge("analytics_agent", END)

    return graph.compile()


# Compiled once at import time and reused across requests.
sales_pipeline = build_sales_pipeline()
