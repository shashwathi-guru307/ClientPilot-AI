"""Data store: MongoDB Atlas when MONGODB_URI is set, else seeded in-memory demo store.
Both expose the same small collection interface so the rest of the app is identical."""
import copy, datetime, uuid
from ..core.config import MONGODB_URI, MONGODB_DB
from ..core.security import hash_password

def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def uid(p=""): return p + uuid.uuid4().hex[:10]

POLICIES = [
    {"document_id":"doc-delivery","title":"Delivery Delay Policy","source":"delivery-policy.txt",
     "content":"If an order is delayed beyond the promised delivery date, support must share the live tracking status and revised delivery date. If delivery is delayed by more than 7 days, the customer may choose a free replacement or a full refund after human approval. Shipping charges are refunded for delays caused by the company."},
    {"document_id":"doc-refund","title":"Refund Policy","source":"refund-policy.txt",
     "content":"Refunds are processed to the original payment method within 5 to 7 business days after approval. Refund requests above 5000 rupees require human approval. Damaged products reported within 48 hours of delivery are eligible for replacement or refund after photo verification."},
    {"document_id":"doc-payment","title":"Payment Issue Policy","source":"payment-policy.txt",
     "content":"If money was debited but the order was not confirmed, the amount is auto-reversed within 3 to 5 business days. Duplicate charges are refunded after payment verification. Never ask customers for card numbers, CVV or OTP."},
    {"document_id":"doc-account","title":"Account Access Policy","source":"account-policy.txt",
     "content":"Customers who cannot access their account can reset their password using the registered email. Support must never ask for passwords or OTP. Locked accounts are unlocked after identity verification."},
    {"document_id":"doc-damage","title":"Product Damage Policy","source":"damage-policy.txt",
     "content":"Damaged or defective products reported within 48 hours qualify for free replacement. A pickup is scheduled within 2 business days and a replacement is shipped after pickup confirmation."},
]

def seed_data():
    return {
      "users":[
        {"user_id":"user-admin","name":"Shashwathi B","email":"admin@clientpilot.ai","password_hash":hash_password("admin123"),"role":"admin","created_at":now()},
        {"user_id":"user-agent","name":"Support Agent","email":"agent@clientpilot.ai","password_hash":hash_password("agent123"),"role":"agent","created_at":now()},
        {"user_id":"user-customer","name":"Priya Sharma","email":"priya@example.com","password_hash":hash_password("customer123"),"role":"customer","created_at":now()},
      ],
      "customers":[
        {"customer_id":"cust-1001","name":"Priya Sharma","email":"priya@example.com","phone":"+91-9000000001","created_at":now()},
        {"customer_id":"cust-1002","name":"Arun Kumar","email":"arun@example.com","phone":"+91-9000000002","created_at":now()},
        {"customer_id":"cust-1003","name":"Meena Rao","email":"meena@example.com","phone":"+91-9000000003","created_at":now()},
      ],
      "orders":[
        {"order_id":"ORD-1001","customer_id":"cust-1001","product":"Laptop","order_date":"2026-12-15","payment_status":"paid","delivery_status":"in_transit_delayed","tracking_id":"TRK-9001","amount":54999},
        {"order_id":"ORD-1002","customer_id":"cust-1002","product":"Wireless Headphones","order_date":"2026-12-18","payment_status":"paid","delivery_status":"delivered","tracking_id":"TRK-9002","amount":2999},
        {"order_id":"ORD-1003","customer_id":"cust-1003","product":"Smartphone","order_date":"2026-12-20","payment_status":"debited_unconfirmed","delivery_status":"not_shipped","tracking_id":"TRK-9003","amount":18999},
      ],
      "tickets":[
        {"ticket_id":"TKT-1001","customer_id":"cust-1002","subject":"Headphones arrived damaged","description":"One earbud is not working.","category":"product_damage","priority":"high","status":"in_progress","assigned_agent":"agent@clientpilot.ai","resolution":"","created_at":now(),"updated_at":now()},
        {"ticket_id":"TKT-1002","customer_id":"cust-1003","subject":"Payment debited, order not confirmed","description":"Money debited for ORD-1003 but no confirmation.","category":"payment_issue","priority":"critical","status":"open","assigned_agent":"","resolution":"","created_at":now(),"updated_at":now()},
      ],
      "approvals":[], "executions":[], "audit_logs":[], "documents":copy.deepcopy(POLICIES), "notifications":[],
    }

class MemoryStore:
    mode = "in-memory-demo"
    def __init__(self): self.data = seed_data()
    def list(self, coll): return copy.deepcopy(self.data.get(coll, []))
    def get(self, coll, key, value):
        for r in self.data.get(coll, []):
            if str(r.get(key)) == str(value): return copy.deepcopy(r)
        return None
    def insert(self, coll, record):
        self.data.setdefault(coll, []).append(copy.deepcopy(record)); return copy.deepcopy(record)
    def update(self, coll, key, value, changes):
        for r in self.data.get(coll, []):
            if str(r.get(key)) == str(value):
                r.update(changes); return copy.deepcopy(r)
        return None
    def delete(self, coll, key, value):
        before = len(self.data.get(coll, []))
        self.data[coll] = [r for r in self.data.get(coll, []) if str(r.get(key)) != str(value)]
        return len(self.data[coll]) < before

class MongoStore:
    mode = "mongodb"
    def __init__(self, uri):
        from pymongo import MongoClient
        self.db = MongoClient(uri, serverSelectionTimeoutMS=5000)[MONGODB_DB]
        self.db.command("ping")
        for coll, rows in seed_data().items():
            if self.db[coll].count_documents({}) == 0 and rows:
                self.db[coll].insert_many(copy.deepcopy(rows))
        for coll, field in [("users","email"),("tickets","status"),("orders","customer_id"),("audit_logs","execution_id")]:
            self.db[coll].create_index(field)
    def list(self, coll): return [{k:v for k,v in r.items() if k != "_id"} for r in self.db[coll].find()]
    def get(self, coll, key, value):
        r = self.db[coll].find_one({key: value})
        return {k:v for k,v in r.items() if k != "_id"} if r else None
    def insert(self, coll, record):
        self.db[coll].insert_one(copy.deepcopy(record)); return copy.deepcopy(record)
    def update(self, coll, key, value, changes):
        self.db[coll].update_one({key: value}, {"$set": changes})
        return self.get(coll, key, value)
    def delete(self, coll, key, value):
        return self.db[coll].delete_one({key: value}).deleted_count > 0

def make_store():
    if MONGODB_URI:
        try: return MongoStore(MONGODB_URI)
        except Exception as e:
            print(f"MongoDB unavailable ({e}); falling back to in-memory demo store")
    return MemoryStore()

store = make_store()
