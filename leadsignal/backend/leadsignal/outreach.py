from .models import Analysis, Draft, Lead


def make_draft(lead: Lead, analysis: Analysis) -> Draft:
    greeting = f"Hi {lead.contact_name}," if lead.contact_name else f"Hello {lead.company_name} team,"
    opportunity = next((item.strip().rstrip(".!?") for item in analysis.opportunities if len(item.split()) >= 3), "")
    if opportunity and analysis.score >= 40:
        action = opportunity[0].lower() + opportunity[1:]
        opening = (
            f"I’m reaching out to {lead.company_name} with an automation idea. "
            f"One option would be to {action}."
        )
    else:
        focus = f" in {lead.industry}" if lead.industry else ""
        opening = (
            f"I’m reaching out to learn which recurring tasks at {lead.company_name}{focus} take up the most time. "
            "I’d be happy to help identify where a small automation could make sense."
        )
    body = f"{greeting}\n\n{opening}\n\nWould you be open to a short conversation to see if this is relevant?\n\nBest,\n[Your name]"
    subject = "Automation ideas for " + " ".join(lead.company_name.split())
    return Draft(subject=subject[:180], body=body)
