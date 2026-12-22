"""Mock external integrations. Replace these classes with real provider clients later;
the interface (tracking / order verification / notification) stays the same."""
from ..database.store import store, now, uid

class MockLogisticsAPI:
    def tracking(self, order: dict) -> dict:
        status = order.get("delivery_status", "unknown")
        history = {
            "in_transit_delayed": ["Order packed", "Shipped from warehouse", "Delayed at regional hub due to weather"],
            "delivered": ["Order packed", "Shipped", "Out for delivery", "Delivered"],
            "not_shipped": ["Order received", "Awaiting payment confirmation"],
        }.get(status, ["Order received"])
        eta = {"in_transit_delayed":"2026-12-24","delivered":"2026-12-20","not_shipped":"pending"}.get(status,"unknown")
        return {"tracking_id": order.get("tracking_id"), "status": status,
                "expected_delivery": eta, "history": history, "provider": "mock-logistics"}

class MockOrderAPI:
    def get_order(self, order_id: str):
        return store.get("orders", "order_id", order_id)
    def verify_owner(self, order: dict, customer_id: str) -> bool:
        return bool(order) and order.get("customer_id") == customer_id

class NotificationService:
    def notify(self, customer_id: str, message: str) -> dict:
        record = {"notification_id": uid("NTF-"), "customer_id": customer_id,
                  "message": message, "channel": "email-simulated", "status": "sent", "created_at": now()}
        store.insert("notifications", record)
        return record

logistics = MockLogisticsAPI(); orders_api = MockOrderAPI(); notifications = NotificationService()
