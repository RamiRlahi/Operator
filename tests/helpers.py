"""Helpers shared by the tests."""

from agent.checkpoint import ApprovalDecision
from agent.models import ToolCall

POLICY_QUERIES = ("refund", "password", "orders")


def approve(**proposal):
    """Approve every proposal, as a named test reviewer."""
    return ApprovalDecision(True, "Approved in test", "Test Reviewer")


def run_checks(tools, ticket_id="TKT-101", customer_id="CUST-001", queries=POLICY_QUERIES):
    """Make the lookups required before an operational action."""
    calls = [("get_ticket", {"ticket_id": ticket_id}), ("check_customer_status", {"customer_id": customer_id})]
    calls += [("search_knowledge_base", {"query": query}) for query in queries]
    for name, arguments in calls:
        result = tools.execute(ToolCall(name=name, arguments=arguments))
        assert not result.is_error, result.output


def action(action_type, payload, key, ticket_id="TKT-101"):
    return ToolCall(name="execute_action", arguments={
        "ticket_id": ticket_id, "action_type": action_type, "payload": payload, "idempotency_key": key,
    })
