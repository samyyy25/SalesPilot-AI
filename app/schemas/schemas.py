from typing import List, Optional, Dict, Any
from pydantic import BaseModel, EmailStr


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class OnboardingChatRequest(BaseModel):
    session_id: str
    message: str


class OnboardingChatResponse(BaseModel):
    session_id: str
    reply: str
    onboarding_complete: bool
    company_profile: Optional[Dict[str, Any]] = None


class LeadIn(BaseModel):
    name: Optional[str] = None
    company: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    industry: Optional[str] = None
    city: Optional[str] = None
    website: Optional[str] = None
    linkedin_url: Optional[str] = None


class LeadImportRequest(BaseModel):
    session_id: str
    leads: List[LeadIn] = []
    generate_demo: bool = False


class RunPipelineRequest(BaseModel):
    session_id: str


class WhatsAppSendRequest(BaseModel):
    session_id: str
    lead_id: str
    message_type: str = "first_message"


class VoiceCallTurnRequest(BaseModel):
    session_id: str
    lead_id: str
    message: str


class CRMUpdateRequest(BaseModel):
    session_id: str
    lead_id: str
    stage: str
    notes: Optional[str] = ""
