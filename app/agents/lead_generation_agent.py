"""
2. Lead Generation Agent
Purpose: bring leads into the system — either imported by the user
(CSV/Excel/CRM/manual) or, if none exist yet, generated as realistic
demo leads for hackathon / trial purposes.

Owns: lead_list
"""
import random

from app.state.graph_state import SalesGraphState

DEMO_INDUSTRIES = ["E-commerce", "Logistics", "Manufacturing", "Healthcare", "SaaS", "Retail"]
DEMO_CITIES = ["Austin", "Chicago", "Denver", "Seattle", "Atlanta", "Miami"]
DEMO_FIRST_NAMES = ["Jordan", "Priya", "Michael", "Sara", "Wei", "Amara", "Diego", "Elena"]
DEMO_LAST_NAMES = ["Lee", "Patel", "Johnson", "Garcia", "Chen", "Okafor", "Silva", "Novak"]


def generate_demo_leads(count: int = 10) -> list:
    """Generate sample leads for demo purposes only — never scrapes real data."""
    leads = []
    for i in range(count):
        first = random.choice(DEMO_FIRST_NAMES)
        last = random.choice(DEMO_LAST_NAMES)
        company = f"{last} {random.choice(['Group', 'Logistics', 'Industries', 'Co', 'Systems'])}"
        leads.append({
            "id": f"demo-{i+1}",
            "name": f"{first} {last}",
            "company_name": company,
            "email": f"{first.lower()}.{last.lower()}@{company.lower().replace(' ', '')}.com",
            "phone": f"+1-555-01{i:02d}",
            "industry": random.choice(DEMO_INDUSTRIES),
            "city": random.choice(DEMO_CITIES),
            "website": f"https://www.{company.lower().replace(' ', '')}.com",
            "linkedin_url": None,
            "source": "demo",
        })
    return leads


def import_leads(raw_rows: list, source: str = "csv") -> list:
    """Normalize user-imported rows (already parsed from CSV/Excel/CRM) into lead dicts."""
    leads = []
    for idx, row in enumerate(raw_rows):
        leads.append({
            "id": row.get("id") or f"import-{idx+1}",
            "name": row.get("name", ""),
            "company_name": row.get("company") or row.get("company_name", ""),
            "email": row.get("email", ""),
            "phone": row.get("phone", ""),
            "industry": row.get("industry", ""),
            "city": row.get("city", ""),
            "website": row.get("website", ""),
            "linkedin_url": row.get("linkedin_url"),
            "source": source,
        })
    return leads


def run_lead_generation(state: SalesGraphState, raw_rows: list = None, source: str = "manual") -> SalesGraphState:
    state["current_agent"] = "lead_generation"
    if raw_rows:
        leads = import_leads(raw_rows, source=source)
    else:
        leads = generate_demo_leads()
    state["lead_list"] = leads
    state["next_agent"] = "lead_qualification"
    return state
