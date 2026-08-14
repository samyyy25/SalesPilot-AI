"""
1. Company Onboarding Agent
Purpose: understand the company through a natural conversation instead
of a form, then produce a structured Company Profile + Company Memory.

Owns: company_profile, company_context, knowledge_base
"""
import json

from app.state.graph_state import SalesGraphState
from app.services.ai_provider import ai_provider
from app.services.memory_service import memory_service
from app.prompts.agent_prompts import ONBOARDING_SYSTEM_PROMPT

REQUIRED_FIELDS = [
    "company_name", "description", "products", "services",
    "pricing", "target_audience", "industries",
]


async def run_onboarding_turn(state: SalesGraphState, user_message: str) -> SalesGraphState:
    """
    Called once per chat turn from the onboarding chat API (not the linear
    pipeline graph, since onboarding is interactive). Appends the turn,
    asks the LLM for the next question OR the final extraction.
    """
    state["current_agent"] = "onboarding"
    messages = state.get("onboarding_messages", [])
    messages.append({"role": "user", "content": user_message})

    transcript = "\n".join(f"{m['role']}: {m['content']}" for m in messages)
    extraction_prompt = (
        f"Conversation so far:\n{transcript}\n\n"
        "If you still need key information (company name, product/service, ideal "
        "customer, industries, pricing, differentiators), ask ONE natural follow-up "
        "question and nothing else. If you have enough to build a full Company "
        "Profile, respond with exactly the token READY_TO_EXTRACT."
    )
    reply = await ai_provider.generate(ONBOARDING_SYSTEM_PROMPT, extraction_prompt)

    if "READY_TO_EXTRACT" in reply or len(messages) >= 8:
        profile_json = await ai_provider.generate(
            ONBOARDING_SYSTEM_PROMPT,
            f"Conversation:\n{transcript}\n\nExtract the structured Company Profile JSON now.",
            json_mode=True,
        )
        profile = _safe_json(profile_json)
        state["company_profile"] = profile
        state["company_context"] = _build_context(profile)
        kb_items = _profile_to_kb(profile)
        state["knowledge_base"] = kb_items
        memory_service.add(state["session_id"], kb_items)
        state["onboarding_complete"] = True
        messages.append({
            "role": "assistant",
            "content": "Thanks — I've got a great picture of your business now. "
                       "Your Company Profile is ready and saved to memory.",
        })
    else:
        messages.append({"role": "assistant", "content": reply})
        state["onboarding_complete"] = False

    state["onboarding_messages"] = messages
    state["next_agent"] = "lead_generation" if state["onboarding_complete"] else "onboarding"
    return state


def _safe_json(text: str) -> dict:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"raw": text}


def _build_context(profile: dict) -> str:
    parts = [
        f"Company: {profile.get('company_name', 'Unknown')}",
        f"Description: {profile.get('description', '')}",
        f"Products: {', '.join(profile.get('products', []) or [])}",
        f"Services: {', '.join(profile.get('services', []) or [])}",
        f"Pricing: {profile.get('pricing', '')}",
        f"Target audience: {profile.get('target_audience', '')}",
        f"Industries: {', '.join(profile.get('industries', []) or [])}",
        f"Differentiators: {profile.get('differentiators', '')}",
    ]
    return "\n".join(parts)


def _profile_to_kb(profile: dict) -> list:
    items = [{"title": "Company Profile", "content": json.dumps(profile), "source_type": "profile"}]
    for faq in profile.get("faqs", []) or []:
        items.append({
            "title": faq.get("q", "FAQ"),
            "content": f"Q: {faq.get('q','')} A: {faq.get('a','')}",
            "source_type": "faq",
        })
    return items
