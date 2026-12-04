from .models import Analysis, LeadInput

SAMPLES = [
    ("Terra & Table", "Food & Beverage", "terra-and-table", "Claire Donovan", "New",
     "A specialty food distributor coordinating weekly stock updates from suppliers by email.", None, ""),
    ("Cedarline Studio", "Professional Services", "cedarline", "Theo Clarke", "Disqualified",
     "A two-person design studio that already uses integrated proposal, invoicing and intake software.", 28, ""),
    ("Bloomwell Health", "Healthcare", "bloomwell", "Sarah Chen", "New",
     "A group of physiotherapy clinics that consolidates appointment counts in a shared spreadsheet.", None, ""),
    ("Northline Freight", "Logistics", "northline", "Daniel Brooks", "Reviewing",
     "A regional freight broker whose dispatch team gathers shipment updates by phone and enters them in spreadsheets.", 72,
     "Collect shipment updates in a structured form and flag overdue updates for dispatch."),
    ("Vertex Solar", "Energy", "vertex-solar", "Priya Patel", "Qualified",
     "A residential solar installer whose sales team manually copies inquiries from web forms into its CRM and schedules consultations.", 84,
     "Route form submissions into the CRM and send a scheduling link after intake."),
    ("Fieldwork Co.", "Construction", "fieldwork", "Marcus Lee", "New",
     "A commercial contractor that coordinates site inspections and collects photos by email.", None, ""),
    ("Harbor & Pine", "Retail", "harbor-pine", "Amelia Foster", "Reviewing",
     "An independent homewares retailer whose team reconciles online and in-store stock in a weekly spreadsheet.", 76,
     "Consolidate inventory exports and surface discrepancies for weekly review."),
    ("Atlas Logistics", "Logistics", "atlas-logistics", "Jordan Rivera", "Qualified",
     "A third-party logistics provider whose operators manually reconcile proof-of-delivery documents with shipment records and follow up on discrepancies.", 92,
     "Match delivery documents to shipment records and route exceptions to operators."),
]


def demo_leads():
    for company, industry, slug, contact, status, description, score, opportunity in SAMPLES:
        lead = LeadInput(
            company_name=company, industry=industry, website=f"https://{slug}.example.com",
            contact_name=contact, contact_email=f"{contact.lower().replace(' ', '.')}@{slug}.example.com",
            status=status, description=description,
        )
        analysis = None
        if score is not None:
            reasoning = f"Synthetic example. {description}"
            analysis = Analysis(score=score, reasoning=reasoning, opportunities=[opportunity] if opportunity else [])
        yield lead, analysis
