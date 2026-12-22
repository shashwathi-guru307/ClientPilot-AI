from ..database.store import store, now, uid
from ..integrations.mock_services import notifications

def execute(ticket: dict, resolution: dict) -> dict:
    """Sensitive/financial actions are never executed automatically: they become approvals."""
    if resolution["requires_approval"]:
        approval = {"approval_id": uid("APR-"), "ticket_id": ticket["ticket_id"],
                    "requested_action": resolution["recommended_action"], "requested_by": "action-agent",
                    "approval_status": "pending", "approved_by": "", "created_at": now()}
        store.insert("approvals", approval)
        store.update("tickets", "ticket_id", ticket["ticket_id"], {"status": "pending_approval", "updated_at": now()})
        return {"action_taken": "approval_requested", "approval": approval, "notification": None}
    note = notifications.notify(ticket["customer_id"], resolution["resolution"])
    store.update("tickets", "ticket_id", ticket["ticket_id"],
                 {"status": "resolved", "resolution": resolution["resolution"], "updated_at": now()})
    return {"action_taken": resolution["recommended_action"], "approval": None, "notification": note}
