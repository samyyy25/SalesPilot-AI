"""
FastAPI application entrypoint.

Run with:  uvicorn app.main:app --reload
Then open  http://localhost:8000  for the demo UI, or
           http://localhost:8000/docs  for interactive API docs.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.config import settings
from app.db.database import init_db
from app.api.routes import auth, onboarding, leads, pipeline, crm, voice, whatsapp, analytics

app = FastAPI(
    title=settings.app_name,
    description="Autonomous multi-agent AI sales platform — onboarding, lead gen, "
                 "qualification, research, outreach, voice, WhatsApp, CRM, and analytics.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


app.include_router(auth.router)
app.include_router(onboarding.router)
app.include_router(leads.router)
app.include_router(pipeline.router)
app.include_router(crm.router)
app.include_router(voice.router)
app.include_router(whatsapp.router)
app.include_router(analytics.router)


@app.get("/health")
def health():
    return {"status": "ok", "ai_provider": settings.ai_provider}


# --- Serve the built-in demo UI ---
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def serve_ui():
    return FileResponse("static/index.html")
