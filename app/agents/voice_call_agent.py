"""
6. Voice Call Agent
Purpose: handle live conversations. Architecture is Speech-to-Text ->
Conversation Memory -> LLM Reasoning -> Text-to-Speech.

This demo simulates STT/TTS (text in, text out) behind a
`VoiceChannel` interface so a real provider (Twilio Voice, LiveKit,
Vapi) can be dropped in later by implementing the same interface —
no agent logic changes.

Owns: conversation_history, meeting_status, call_summary
"""
import json
from abc import ABC, abstractmethod

from app.state.graph_state import SalesGraphState
from app.services.ai_provider import ai_provider
from app.prompts.agent_prompts import VOICE_AGENT_SYSTEM_PROMPT


class VoiceChannel(ABC):
    """Implement this for a real telephony provider."""

    @abstractmethod
    async def speech_to_text(self, audio_or_text: str) -> str: ...

    @abstractmethod
    async def text_to_speech(self, text: str) -> str: ...


class SimulatedVoiceChannel(VoiceChannel):
    """Text-in/text-out stand-in used by the demo and by automated tests."""

    async def speech_to_text(self, audio_or_text: str) -> str:
        return audio_or_text  # already text in simulated mode

    async def text_to_speech(self, text: str) -> str:
        return text  # would return audio bytes/URL with a real TTS provider


def get_voice_channel() -> VoiceChannel:
    # Real providers (TwilioVoiceChannel, LiveKitChannel, VapiChannel) would be
    # selected here based on settings.voice_provider.
    return SimulatedVoiceChannel()


async def handle_call_turn(state: SalesGraphState, lead: dict, caller_message: str) -> SalesGraphState:
    state["current_agent"] = "voice_call"
    channel = get_voice_channel()
    heard = await channel.speech_to_text(caller_message)

    history = state.get("conversation_history", [])
    history.append({"role": "lead", "content": heard})

    system = VOICE_AGENT_SYSTEM_PROMPT.format(company_name=state.get("company_profile", {}).get("company_name", "our company"))
    transcript = "\n".join(f"{h['role']}: {h['content']}" for h in history)
    reply = await ai_provider.generate(system, f"Lead: {json.dumps(lead)}\n\nTranscript:\n{transcript}\n\nRespond now.")

    spoken = await channel.text_to_speech(reply)
    history.append({"role": "agent", "content": spoken})
    state["conversation_history"] = history

    meeting_status = state.get("meeting_status", {})
    if "book" in reply.lower() or "meeting" in caller_message.lower():
        meeting_status[lead["id"]] = "meeting_booked"
    state["meeting_status"] = meeting_status
    state["next_agent"] = "crm"
    return state


async def end_call_and_summarize(state: SalesGraphState, lead: dict) -> SalesGraphState:
    history = state.get("conversation_history", [])
    transcript = "\n".join(f"{h['role']}: {h['content']}" for h in history)
    summary = await ai_provider.generate(
        "Summarize this sales call in 2-3 sentences, noting outcome and next step.",
        transcript,
    )
    call_summary = state.get("call_summary", {})
    call_summary[lead["id"]] = summary
    state["call_summary"] = call_summary
    return state
