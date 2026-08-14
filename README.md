Team Name: Cookies
Project Name: SalesPilot AI – Autonomous AI Sales Employee
Track: AI / Generative AI

Team Lead:
Shourya Gaur
Role: Team Lead & Backend/AI Architect
Contact: +91 6388544535

Team Members:

1. Samriddhi Tripathi
   Role: AI Research & Voice AI Engineer
   Contact: +91 9580883197

2. Yash Pratap Singh
   Role: Frontend & UI/UX Developer
   Contact: +91 9415392155

3. Nishtha Shukla
   Role: Sales Strategy, WhatsApp & Documentation
   Contact: +91 9569989288



# SalesPilot AI — Demo

An autonomous multi-agent AI sales employee: it interviews you about your
business, brings in leads, qualifies and researches them, writes
personalized outreach, runs simulated voice calls and WhatsApp
conversations, manages a CRM pipeline, and reports on performance —
all orchestrated by **LangGraph** over a **FastAPI** backend.

This build is tuned to run **the moment you clone it** — no API keys,
no Postgres, no Redis required. Every "real" integration point (LLM
provider, voice telephony, WhatsApp) is behind a small interface with a
working simulated/mock implementation, so you can see the whole
pipeline work today and swap in real providers when you're ready.

## Quick start (one command)

```bash
python -m venv venv && source venv/bin/activate   # optional but recommended
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Then open:
- **http://localhost:8000** — the demo UI ("Field Console")
- **http://localhost:8000/docs** — interactive Swagger API docs

That's it. No `.env` file is required — defaults are baked in
(`AI_PROVIDER=mock`, SQLite database, simulated voice/WhatsApp).

## What "mock" mode does

With `AI_PROVIDER=mock` (the default), the AI provider abstraction
returns realistic, deterministic, template-based responses instead of
calling a real LLM. This means:
- Onboarding chat still walks through the interview naturally.
- Lead scoring, research, and pitch generation all produce sensible output.
- The **entire 9-agent pipeline runs end to end with zero setup.**

When you're ready to use a real model, copy `.env.example` to `.env` and set:

```
AI_PROVIDER=anthropic        # or openai | gemini | groq | openrouter | ollama
ANTHROPIC_API_KEY=sk-...
```

No other code changes are needed — every agent calls the same
`ai_provider.generate(...)` interface (see `app/services/ai_provider.py`).

## Using the demo UI

The UI walks the same path a business owner would take:

1. **Onboarding** — chat naturally; the agent extracts a structured
   Company Profile once it has enough information.
2. **Leads** — generate demo leads instantly, or upload a CSV
   (`name, company, email, phone, industry, city, website, linkedin_url`).
3. **Run Pipeline** — one click runs Lead Qualification → Research →
   Sales Pitch → CRM → Analytics through the compiled LangGraph graph.
4. **Outreach** — see the generated email, WhatsApp message, LinkedIn
   message, cold-call script, meeting pitch, and objection handling
   for every lead.
5. **Voice** — have a simulated call turn-by-turn with a chosen lead
   (text stands in for speech).
6. **WhatsApp** — send a simulated message of any type to a lead.
7. **CRM Board** — a Kanban-style pipeline; advance leads through
   stages.
8. **Analytics** — pipeline metrics and an AI-written summary.

## Project structure

```
app/
  agents/        # one file per LangGraph agent (the 9 from the spec)
  graphs/         # LangGraph StateGraph wiring — the only place that
                  # decides what runs after what
  state/          # the single shared SalesGraphState schema
  services/       # ai_provider (multi-vendor abstraction), memory_service
                  # (RAG placeholder), session_store (in-memory state store)
  repositories/   # SQLAlchemy persistence, isolated from agent logic
  db/             # engine/session + ORM models (Users, Company, Leads, ...)
  schemas/        # Pydantic request/response models
  api/routes/     # one router per feature area
  prompts/        # every agent's system prompt, versioned separately from code
  core/           # JWT auth helpers
  config.py       # all environment variables, read once
  main.py         # FastAPI app + static UI mount
static/           # the demo UI (plain HTML/CSS/JS, no build step)
```

## Architecture notes

- **Agents never call each other.** Every agent reads/writes only the
  fields it owns on `SalesGraphState`; `app/graphs/sales_graph.py` is
  the only place execution order is decided (LangGraph edges).
- **Onboarding is interactive**, so it's driven turn-by-turn from the
  API rather than as a linear pipeline node.
- **Voice and WhatsApp are event-driven** (per call / per message),
  compiled as their own graphs sharing the same state schema.
- **State persistence** is in-memory per session for the demo
  (`app/services/session_store.py`). Swap for Redis in production —
  the module's `get`/`save` interface is the only thing that needs to
  change.
- **RAG / Company Memory** uses simple keyword-overlap retrieval
  (`app/services/memory_service.py`) so no vector DB is required to
  try the demo. Swap in pgvector/Chroma/Pinecone behind the same
  `search()` method for production.

## Moving to production

| Component        | Demo default              | Production swap                          |
|-------------------|----------------------------|--------------------------------------------|
| Database          | SQLite                     | Postgres (`DATABASE_URL` in `.env`)         |
| AI provider       | Mock (offline)              | OpenAI / Anthropic / Gemini / Groq / OpenRouter / Ollama |
| Session state     | In-memory dict              | Redis                                       |
| Vector search      | Keyword overlap              | pgvector / Chroma / Pinecone                |
| Voice              | Simulated text turns         | Twilio Voice / LiveKit / Vapi               |
| WhatsApp           | Simulated send               | Twilio WhatsApp Sandbox / WhatsApp Cloud API|
| Auth               | JWT (already implemented)    | Same — add SSO/OAuth if needed              |
| Background jobs    | FastAPI `BackgroundTasks`    | Celery + Redis for heavier workloads        |

## Lead CSV format

```
name,company,email,phone,industry,city,website,linkedin_url
Jordan Lee,Lee Logistics,jordan@leelogistics.com,+1-555-0100,Logistics,Denver,https://leelogistics.com,
```
