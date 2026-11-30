"""AI notices for staff and customers (EU AI Act, Article 50).

The application adds these notices itself, so they never depend on the model.
"""

import os


def company() -> str:
    return os.getenv("COMPANY_NAME", "").strip() or "Example Shop"


def support_contact() -> str:
    return os.getenv("SUPPORT_CONTACT", "").strip() or "support@example.com"


def run_notice(model: str, is_ai: bool) -> str:
    """Shown to staff before and during a run."""
    if not is_ai:
        return ("Scripted demo: this mode follows fixed rules and does not use an AI model. "
                "You must approve each change before it is saved.")
    return (f"You are using The Operator, an AI agent working for {company()} (model: {model}). "
            "It can make mistakes. You must approve each change before it is saved.")


def approval_notice(model: str, is_ai: bool) -> str:
    """Shown to staff on every approval request."""
    if not is_ai:
        return "Proposed by the scripted demo, not an AI model. Check the ticket, order and policy before you approve."
    return (f"Proposed by an AI agent working for {company()} (model: {model}). It can make mistakes. "
            "Check the ticket, order and policy before you approve.")


def customer_notice(is_ai: bool) -> str:
    """Placed at the top of every customer email and draft."""
    author = "an AI system" if is_ai else "an automated system (scripted demo, not AI)"
    return (f"This message was written by {author} for {company()} and approved by a member of our "
            f"support team. To contact a person, use {support_contact()}.")


def with_customer_notice(body: str, is_ai: bool) -> str:
    notice = customer_notice(is_ai)
    return body if body.startswith(notice) else f"{notice}\n\n{body}"
