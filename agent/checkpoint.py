"""
Human Checkpoint Module for The Operator.
Pauses every new write, shows a person the proposal and the facts needed to
review it, and records who decided.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, Optional


@dataclass(frozen=True)
class ApprovalDecision:
    """A decision on one write. An approval is valid only with an approver name."""

    approved: bool
    reason: str
    approver: str = ""
    timed_out: bool = False


def format_context(context: Optional[Dict[str, Any]]) -> str:
    """Turn the review facts into plain text for the terminal."""
    if not context:
        return ""
    lines = [context["notice"], ""]
    ticket = context.get("ticket")
    if ticket:
        lines += [
            f"Subject:         {ticket['subject']}",
            f"Message:         {ticket['message']}",
            f"Sender:          {ticket['sender']} (registered email: {ticket['registered_email']})",
        ]
    order = context.get("order")
    if order:
        lines.append(f"Order:           {order['order_id']}, {order['item']}, paid ${order['amount']:.2f}, "
                     f"{order['status']}, bought {str(order.get('purchased_at') or 'unknown')[:10]}")
    refund = context.get("refund")
    if refund:
        lines.append(f"Refund limit:    ${refund['already_refunded']:.2f} already refunded, "
                     f"${refund['remaining_after']:.2f} left after this refund")
    for name, done in context["checks"].items():
        lines.append(f"{'[done]' if done else '[not done]':<16} {name}")
    for policy in context["policies"]:
        lines.append(f"Policy:          [{policy['id']}] {policy['content']}")
    if context.get("stated_reason"):
        lines.append(f"Agent's reason:  {context['stated_reason']} (may be wrong)")
    return "\n".join(lines)


class HumanCheckpoint:
    def __init__(self, mode: str = "interactive", auto_approve: bool = False, approver: str = ""):
        """
        mode: 'interactive' (asks a person in the terminal) or 'headless' (tests and evaluation only).
        auto_approve: In headless mode, approve valid actions automatically.
        approver: Name saved with each decision. Interactive mode asks for it if it is missing.
        """
        self.mode = mode
        self.auto_approve = auto_approve
        self.approver = "test harness (automatic)" if mode == "headless" else approver.strip()
        self.decision_history: list = []

    def request_approval(
        self,
        ticket_id: str,
        action_type: str,
        payload: Dict[str, Any],
        idempotency_key: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> ApprovalDecision:
        """Show the proposal and return the decision."""
        if self.mode == "headless":
            reason = ("Auto-approved by headless test harness policy." if self.auto_approve
                      else "Blocked by headless test harness default-deny policy.")
            return self._record(ticket_id, action_type, idempotency_key, self.auto_approve, reason)

        line = "=" * 65
        print(f"\n{line}\n                HUMAN CHECKPOINT GATEKEEPER\n{line}")
        review = format_context(context)
        if review:
            print(review + "\n" + "-" * 65)
        print(f"Ticket ID:       {ticket_id}\nAction Type:     {action_type}\n"
              f"Idempotency Key: {idempotency_key}\nAction Payload:  {payload}\n" + "-" * 65)

        # Closing the input or pressing Ctrl+C always means "no".
        try:
            while not self.approver:
                self.approver = input("Your name (saved in the audit log): ").strip()
            answer = input("Authorize this state-modifying action? [y/N / enter rejection reason]: ").strip()
        except (EOFError, KeyboardInterrupt):
            answer = "n"

        approved = answer.lower() in ("y", "yes")
        if approved:
            reason = "Approved by human operator."
        else:
            reason = answer if answer.lower() not in ("", "n", "no") else "Rejected by human operator."
        print(f"[Human Checkpoint] Action {'APPROVED.' if approved else 'REJECTED: ' + reason}")
        return self._record(ticket_id, action_type, idempotency_key, approved, reason)

    def _record(self, ticket_id: str, action_type: str, idempotency_key: str,
                approved: bool, reason: str) -> ApprovalDecision:
        self.decision_history.append({
            "ticket_id": ticket_id,
            "action_type": action_type,
            "idempotency_key": idempotency_key,
            "approved": approved,
            "approver": self.approver,
            "reason": reason,
            "decided_at": datetime.now(timezone.utc).isoformat(),
        })
        return ApprovalDecision(approved, reason, self.approver)
