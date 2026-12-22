from ..database.store import store
from ..integrations.mock_services import logistics, orders_api

def investigate(classification: dict, customer_id: str) -> dict:
    customer = store.get("customers", "customer_id", customer_id)
    order_id = classification["entities"].get("order_id")
    order = orders_api.get_order(order_id) if order_id else None
    if not order:  # fall back to the customer's most recent order
        mine = [o for o in store.list("orders") if o["customer_id"] == customer_id]
        order = mine[-1] if mine else None
    findings = {"customer_found": bool(customer), "customer": customer,
                "order": order, "order_verified": orders_api.verify_owner(order, customer_id) if order else False,
                "tracking": logistics.tracking(order) if order else None,
                "notes": []}
    if not customer: findings["notes"].append("Customer record not found; human review needed.")
    if not order: findings["notes"].append("No matching order found; ask customer for order ID.")
    if order and not findings["order_verified"]: findings["notes"].append("Order does not belong to this customer.")
    return findings
