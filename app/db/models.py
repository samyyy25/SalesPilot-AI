"""
ORM models. One class per table, matching the spec's data model:
Users, Company, Products, KnowledgeBase, Leads, LeadScores, Calls,
Messages, CRM, Meetings, Analytics, ConversationLogs.
"""
import uuid
from datetime import datetime

from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey, JSON
)
from sqlalchemy.orm import relationship

from app.db.database import Base


def gen_id() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=gen_id)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    companies = relationship("Company", back_populates="owner")


class Company(Base):
    __tablename__ = "companies"

    id = Column(String, primary_key=True, default=gen_id)
    owner_id = Column(String, ForeignKey("users.id"))
    name = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    industry = Column(String, nullable=True)
    location = Column(String, nullable=True)
    website = Column(String, nullable=True)
    pricing = Column(Text, nullable=True)
    target_audience = Column(Text, nullable=True)
    differentiators = Column(Text, nullable=True)
    onboarding_complete = Column(Boolean, default=False)
    profile_json = Column(JSON, default=dict)     # full structured Company Profile
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="companies")
    products = relationship("Product", back_populates="company")
    knowledge_items = relationship("KnowledgeBaseItem", back_populates="company")
    leads = relationship("Lead", back_populates="company")


class Product(Base):
    __tablename__ = "products"

    id = Column(String, primary_key=True, default=gen_id)
    company_id = Column(String, ForeignKey("companies.id"))
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    price = Column(String, nullable=True)

    company = relationship("Company", back_populates="products")


class KnowledgeBaseItem(Base):
    """A chunk of onboarding material (FAQ, brochure text, website copy...)."""
    __tablename__ = "knowledge_base"

    id = Column(String, primary_key=True, default=gen_id)
    company_id = Column(String, ForeignKey("companies.id"))
    source_type = Column(String, default="text")   # faq | brochure | website | document
    title = Column(String, nullable=True)
    content = Column(Text, nullable=False)
    embedding = Column(JSON, nullable=True)          # placeholder vector (list[float])
    created_at = Column(DateTime, default=datetime.utcnow)

    company = relationship("Company", back_populates="knowledge_items")


class Lead(Base):
    __tablename__ = "leads"

    id = Column(String, primary_key=True, default=gen_id)
    company_id = Column(String, ForeignKey("companies.id"))
    name = Column(String, nullable=True)
    company_name = Column(String, nullable=True)
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    industry = Column(String, nullable=True)
    city = Column(String, nullable=True)
    website = Column(String, nullable=True)
    linkedin_url = Column(String, nullable=True)
    source = Column(String, default="manual")        # manual | csv | excel | crm_import | demo
    created_at = Column(DateTime, default=datetime.utcnow)

    company = relationship("Company", back_populates="leads")
    score = relationship("LeadScore", back_populates="lead", uselist=False)
    crm_record = relationship("CRMRecord", back_populates="lead", uselist=False)


class LeadScore(Base):
    __tablename__ = "lead_scores"

    id = Column(String, primary_key=True, default=gen_id)
    lead_id = Column(String, ForeignKey("leads.id"))
    company_size_score = Column(Float, default=0)
    industry_match_score = Column(Float, default=0)
    budget_estimate_score = Column(Float, default=0)
    decision_maker_score = Column(Float, default=0)
    buying_intent_score = Column(Float, default=0)
    location_match_score = Column(Float, default=0)
    engagement_score = Column(Float, default=0)
    total_score = Column(Float, default=0)
    priority = Column(String, default="low")          # low | medium | high
    research_summary = Column(Text, nullable=True)
    buying_signals = Column(JSON, default=list)
    conversation_hooks = Column(JSON, default=list)

    lead = relationship("Lead", back_populates="score")


class CRMRecord(Base):
    __tablename__ = "crm_records"

    id = Column(String, primary_key=True, default=gen_id)
    lead_id = Column(String, ForeignKey("leads.id"))
    stage = Column(String, default="new_lead")
    # new_lead -> qualified -> contacted -> interested -> meeting_booked -> proposal_sent -> won/lost
    notes = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    lead = relationship("Lead", back_populates="crm_record")


class Call(Base):
    __tablename__ = "calls"

    id = Column(String, primary_key=True, default=gen_id)
    lead_id = Column(String, ForeignKey("leads.id"))
    provider = Column(String, default="simulated")
    transcript = Column(JSON, default=list)
    summary = Column(Text, nullable=True)
    meeting_booked = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Message(Base):
    """WhatsApp / email message log."""
    __tablename__ = "messages"

    id = Column(String, primary_key=True, default=gen_id)
    lead_id = Column(String, ForeignKey("leads.id"))
    channel = Column(String, default="whatsapp")      # whatsapp | email | linkedin
    direction = Column(String, default="outbound")     # outbound | inbound
    body = Column(Text, nullable=False)
    status = Column(String, default="sent")            # sent | delivered | read | replied
    created_at = Column(DateTime, default=datetime.utcnow)


class Meeting(Base):
    __tablename__ = "meetings"

    id = Column(String, primary_key=True, default=gen_id)
    lead_id = Column(String, ForeignKey("leads.id"))
    scheduled_time = Column(DateTime, nullable=True)
    status = Column(String, default="pending")          # pending | confirmed | completed | cancelled
    notes = Column(Text, nullable=True)


class AnalyticsSnapshot(Base):
    __tablename__ = "analytics_snapshots"

    id = Column(String, primary_key=True, default=gen_id)
    company_id = Column(String, ForeignKey("companies.id"))
    period = Column(String, default="daily")             # daily | weekly
    metrics_json = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)


class ConversationLog(Base):
    """Full turn-by-turn log for onboarding chat + any agent conversation."""
    __tablename__ = "conversation_logs"

    id = Column(String, primary_key=True, default=gen_id)
    session_id = Column(String, index=True)
    company_id = Column(String, ForeignKey("companies.id"), nullable=True)
    agent = Column(String, default="onboarding")
    role = Column(String, default="user")                 # user | assistant | system
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
