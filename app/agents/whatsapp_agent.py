"""
7. WhatsApp Agent
Purpose: automate WhatsApp communication end to end — first touch,
follow-ups, reminders, confirmations, offers, and re-engagement.

Behind a `WhatsAppChannel` interface so Twilio Sandbox / WhatsApp Cloud
API can be plugged in later without touching agent logic. Defaults to
a simulated in-memory channel for the demo.

Owns: whatsapp_history
"""
from abc import ABC, abstractmethod
from datetime import datetime

from app.state.graph_state import SalesGraphState
from app.services.ai_provider import ai_provider
from app.prompts.agent_prompts import WHATSAPP_SYSTEM_PROMPT

MESSAGE_TYPES = ["first_message", "follow_up", "reminder", "meeting_confirmation", "offer", "re_engagement"]


class WhatsAppChannel(ABC):
    @abstractmethod
    async def send(self, phone: str, message: str) -> dict: ...


class SimulatedWhatsAppChannel(WhatsAppChannel):
    async def send(self, phone: str, message: str) -> dict:
        return {"status": "sent", "provider": "simulated", "to": phone, "sent_at": datetime.utcnow().isoformat()}


def get_whatsapp_channel() -> WhatsAppChannel:
    # A TwilioWhatsAppChannel / CloudAPIChannel would be selected here based
    # on settings.whatsapp_provider once real credentials are configured.
    return SimulatedWhatsAppChannel()


async def send_whatsapp_message(state: SalesGraphState, lead: dict, message_type: str) -> SalesGraphState:
    state["current_agent"] = "whatsapp"
    if message_type not in MESSAGE_TYPES:
        message_type = "first_message"

    system = WHATSAPP_SYSTEM_PROMPT.format(message_type=message_type)
    company_context = state.get("company_context", "")
    research = state.get("research_data", {}).get(lead["id"], {})
    prompt = f"Company context:\n{company_context}\n\nLead: {lead}\n\nResearch: {research}"
    body = await ai_provider.generate(system, prompt)

    channel = get_whatsapp_channel()
    result = await channel.send(lead.get("phone", ""), body)

    history = state.get("whatsapp_history", [])
    history.append({
        "lead_id": lead["id"], "message_type": message_type, "body": body,
        **result,
    })
    state["whatsapp_history"] = history
    state["next_agent"] = "crm"
    return state
