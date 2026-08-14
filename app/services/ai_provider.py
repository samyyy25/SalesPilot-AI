"""
AI provider abstraction.

Every agent calls `ai_provider.generate(system, prompt, json_mode=...)`
and never touches a vendor SDK directly. Switching providers is a one
line change in .env (AI_PROVIDER=openai|anthropic|gemini|groq|openrouter|
ollama|mock) — no business logic changes anywhere else.

`mock` needs no API key at all: it produces realistic, deterministic,
template-based JSON/text so the full 9-agent pipeline is runnable the
moment you clone the repo. This is the default for the demo.
"""
import json
import re
from abc import ABC, abstractmethod
from typing import Optional

import httpx

from app.config import settings


class AIProvider(ABC):
    @abstractmethod
    async def generate(self, system: str, prompt: str, json_mode: bool = False) -> str:
        ...


class MockProvider(AIProvider):
    """Deterministic offline provider so the whole demo runs with zero API keys."""

    async def generate(self, system: str, prompt: str, json_mode: bool = False) -> str:
        # Routing is based ONLY on `system` (authored by us, agent-specific)
        # — never on `prompt`, which embeds lead/company data that can
        # accidentally contain trigger words (e.g. every lead has an
        # "email" field, which would falsely match an "email" keyword
        # check if we scanned the whole prompt).
        system_text = system.lower()

        if json_mode:
            return self._mock_json(system_text, prompt)

        system_words = set(re.findall(r"[a-z_]+", system_text))

        if "onboarding" in system_words:
            # Conversational onboarding follow-up question (no asset requested yet).
            return ("That's helpful — could you tell me a bit more about who your ideal "
                    "customer is, and what industries you typically sell into?")
        if "analytics agent" in system_text:
            return ("Pipeline is healthy: leads are moving from qualification into outreach "
                    "with no bottlenecks yet. Keep an eye on meeting-booked conversion as "
                    "call volume increases.")
        if "summarize this sales call" in system_text:
            booked = "meeting" in prompt.lower() and "book" in prompt.lower()
            if booked:
                return "The lead engaged well and agreed to book a meeting. Next step: send a " \
                       "calendar invite and a recap of what was discussed."
            return "The call covered an introduction and initial qualifying questions. The lead " \
                   "didn't commit to next steps yet — follow up in a few days with more context."
        if "voice agent" in system_text or "warm, professional ai sales voice agent" in system_text:
            prompt_text = prompt.lower()
            if "meeting" in prompt_text or "book" in prompt_text:
                return "I'd love to get that on the calendar — I have openings Tuesday or Thursday " \
                       "afternoon this week. Which works better for you?"
            return "Thanks for taking my call! I wanted to quickly introduce myself and see if this " \
                   "is something worth exploring for your team — do you have a couple of minutes?"
        if "outreach email with a subject line" in system_text:
            return (
                "Subject: Quick idea for {{company}}\n\n"
                "Hi {{first_name}},\n\n"
                "I noticed {{company}} has been growing in {{industry}} — wanted to share "
                "how teams like yours use us to save time and close more deals. "
                "Open to a 15-minute chat this week?\n\nBest,\nThe Sales Team"
            )
        if "whatsapp first-touch message" in system_text or "whatsapp agent" in system_text:
            return "Hi {{first_name}} 👋 quick one — got 2 min to see how we could help {{company}}?"
        if "linkedin connection" in system_text:
            return "Hi {{first_name}} — came across {{company}} and loved what you're building in " \
                   "{{industry}}. Would love to connect and share something relevant."
        if "cold call opening script" in system_text:
            return "Hi, this is {{agent_name}} calling from {{our_company}}. Do you have 30 seconds? " \
                   "I'll be quick — we help companies like {{company}} with {{value_prop}}."
        if "meeting pitch" in system_text:
            return "Thanks for making time — in short, {{our_company}} helps teams like {{company}} " \
                   "cut fulfillment costs and errors within the first 30 days. Want the details?"
        if "objection-handling" in system_text:
            return "Totally understand the concern about {{objection_topic}} — most customers felt " \
                   "the same before seeing the ROI in the first 30 days. Want me to show you the numbers?"
        return "Here is a tailored response based on the company's context and the lead's profile."

    def _mock_json(self, text: str, prompt: str) -> str:
        # Order matters: check the most specific / least ambiguous agent
        # first, since generic words like "company profile" can appear
        # inside other agents' prompts too (e.g. the qualification prompt
        # references "the company profile"). Each branch below is keyed
        # to a phrase that only that agent's system prompt actually uses.
        if "lead qualification agent" in text or "score this lead" in text:
            return json.dumps({
                "company_size_score": 8, "industry_match_score": 9,
                "budget_estimate_score": 7, "decision_maker_score": 6,
                "buying_intent_score": 7, "location_match_score": 8,
                "engagement_score": 5,
            })
        if "research agent" in text:
            return json.dumps({
                "website_summary": "Growing mid-market company expanding operations.",
                "industry": "E-commerce",
                "pain_points": ["Manual fulfillment", "High labor costs", "Order errors"],
                "competitors": ["Competitor A", "Competitor B"],
                "latest_news": "Recently raised a funding round to expand warehouse capacity.",
                "possible_needs": ["Automation", "Cost reduction", "Scalability"],
                "buying_signals": ["Hiring warehouse staff", "New facility announcement"],
                "conversation_hooks": ["Congrats on the new facility — how are you handling fulfillment scale?"],
            })
        if "analytics agent" in text:
            return json.dumps({"summary": "Pipeline healthy, conversion trending up week over week."})
        if "onboarding agent" in text:
            return json.dumps({
                "company_name": "Acme Robotics",
                "description": "Acme Robotics builds AI-powered warehouse automation robots.",
                "products": ["AutoPick Robot", "Warehouse OS Software"],
                "services": ["Installation", "24/7 Support", "Training"],
                "pricing": "Starting at $2,500/month per unit",
                "target_audience": "Mid-size e-commerce warehouses (50-500 employees)",
                "industries": ["E-commerce", "Logistics", "Manufacturing"],
                "location": "Austin, TX",
                "differentiators": "40% faster picking, no-code integration, 6-week deployment",
                "faqs": [{"q": "Do you offer a trial?", "a": "Yes, a 30-day pilot program."}],
            })
        return json.dumps({"result": "ok"})


class HTTPJSONProvider(AIProvider):
    """
    Base class for real vendor providers that speak simple JSON HTTP APIs.
    Subclasses supply the endpoint, headers, and payload/response shape.
    """

    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model

    async def _post(self, url: str, headers: dict, payload: dict) -> dict:
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            return resp.json()

    @staticmethod
    def _strip_json_fences(text: str) -> str:
        return re.sub(r"```json|```", "", text).strip()


class OpenAIProvider(HTTPJSONProvider):
    async def generate(self, system: str, prompt: str, json_mode: bool = False) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        data = await self._post(
            "https://api.openai.com/v1/chat/completions",
            {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            payload,
        )
        return data["choices"][0]["message"]["content"]


class AnthropicProvider(HTTPJSONProvider):
    async def generate(self, system: str, prompt: str, json_mode: bool = False) -> str:
        payload = {
            "model": self.model or "claude-sonnet-4-6",
            "max_tokens": 1024,
            "system": system,
            "messages": [{"role": "user", "content": prompt}],
        }
        data = await self._post(
            "https://api.anthropic.com/v1/messages",
            {"x-api-key": self.api_key, "anthropic-version": "2023-06-01", "Content-Type": "application/json"},
            payload,
        )
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
        return self._strip_json_fences(text) if json_mode else text


class GeminiProvider(HTTPJSONProvider):
    async def generate(self, system: str, prompt: str, json_mode: bool = False) -> str:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model or 'gemini-1.5-flash'}:generateContent?key={self.api_key}"
        )
        payload = {"contents": [{"parts": [{"text": f"{system}\n\n{prompt}"}]}]}
        data = await self._post(url, {"Content-Type": "application/json"}, payload)
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return self._strip_json_fences(text) if json_mode else text


class GroqProvider(HTTPJSONProvider):
    async def generate(self, system: str, prompt: str, json_mode: bool = False) -> str:
        payload = {
            "model": self.model or "llama-3.1-70b-versatile",
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        }
        data = await self._post(
            "https://api.groq.com/openai/v1/chat/completions",
            {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            payload,
        )
        return data["choices"][0]["message"]["content"]


class OpenRouterProvider(HTTPJSONProvider):
    async def generate(self, system: str, prompt: str, json_mode: bool = False) -> str:
        payload = {
            "model": self.model or "openai/gpt-4o-mini",
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        }
        data = await self._post(
            "https://openrouter.ai/api/v1/chat/completions",
            {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            payload,
        )
        return data["choices"][0]["message"]["content"]


class OllamaProvider(HTTPJSONProvider):
    def __init__(self, base_url: str, model: str):
        super().__init__(api_key="", model=model)
        self.base_url = base_url

    async def generate(self, system: str, prompt: str, json_mode: bool = False) -> str:
        payload = {
            "model": self.model or "llama3",
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            "stream": False,
        }
        data = await self._post(f"{self.base_url}/api/chat", {"Content-Type": "application/json"}, payload)
        return data["message"]["content"]


def get_provider() -> AIProvider:
    """Factory: reads AI_PROVIDER from settings and returns the right client."""
    provider = settings.ai_provider.lower()
    model = settings.ai_model

    if provider == "openai":
        return OpenAIProvider(settings.openai_api_key, model)
    if provider == "anthropic":
        return AnthropicProvider(settings.anthropic_api_key, model)
    if provider == "gemini":
        return GeminiProvider(settings.gemini_api_key, model)
    if provider == "groq":
        return GroqProvider(settings.groq_api_key, model)
    if provider == "openrouter":
        return OpenRouterProvider(settings.openrouter_api_key, model)
    if provider == "ollama":
        return OllamaProvider(settings.ollama_base_url, model)
    return MockProvider()


ai_provider = get_provider()
