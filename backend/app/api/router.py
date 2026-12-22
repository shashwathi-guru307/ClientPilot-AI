import io, time
from collections import Counter, defaultdict
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from ..core.security import hash_password, verify_password, make_token, current_user, require_role
from ..database.store import store, now, uid
from ..models.schemas import *
from ..agents.classification import classify
from ..agents.retrieval import search
from ..agents.orchestrator import run_workflow
from ..agents.monitoring import audit
from ..integrations.mock_services import logistics

api = APIRouter(prefix="/api")
STAFF = require_role("admin", "agent")

def public_user(u): return {k: u[k] for k in ("user_id","name","email","role","created_at")}

@api.post("/auth/register", status_code=201)
def register(body: RegisterIn):
    if store.get("users", "email", body.email): raise HTTPException(409, "Email already registered")
    role = body.role if body.role in ("customer","agent") else "customer"  # never self-register as admin
    user = {"user_id": uid("user-"), "name": body.name, "email": body.email,
            "password_hash": hash_password(body.password), "role": role, "created_at": now()}
    store.insert("users", user); audit(user["user_id"], "register", user["email"])
    return {"token": make_token(user), "user": public_user(user)}

@api.post("/auth/login")
def login(body: LoginIn):
    user = store.get("users", "email", body.email)
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(401, "Invalid email or password")
    audit(user["user_id"], "login", user["email"])
    return {"token": make_token(user), "user": public_user(user)}

@api.get("/auth/me")
def me(user=Depends(current_user)):
    record = store.get("users", "user_id", user["sub"])
    if not record: raise HTTPException(404, "User not found")
    return public_user(record)

@api.get("/customers")
def list_customers(user=Depends(STAFF)): return store.list("customers")

@api.get("/customers/{customer_id}")
def get_customer(customer_id: str, user=Depends(STAFF)):
    c = store.get("customers", "customer_id", customer_id)
    if not c: raise HTTPException(404, "Customer not found")
    return c

@api.post("/customers", status_code=201)
def create_customer(body: CustomerIn, user=Depends(STAFF)):
    c = {"customer_id": uid("cust-"), **body.model_dump(), "created_at": now()}
    store.insert("customers", c); audit(user["sub"], "create_customer", c["customer_id"])
    return c

@api.post("/tickets", status_code=201)
def create_ticket(body: TicketIn, user=Depends(current_user)):
    t = {"ticket_id": uid("TKT-"), **body.model_dump(), "status": "open",
         "assigned_agent": "", "resolution": "", "created_at": now(), "updated_at": now()}
    store.insert("tickets", t); audit(user["sub"], "create_ticket", t["ticket_id"])
    return t

@api.get("/tickets")
def list_tickets(status: str = "", category: str = "", limit: int = Query(50, le=200), offset: int = 0, user=Depends(current_user)):
    rows = store.list("tickets")
    if status: rows = [r for r in rows if r["status"] == status]
    if category: rows = [r for r in rows if r["category"] == category]
    return {"total": len(rows), "items": rows[offset:offset+limit]}

@api.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: str, user=Depends(current_user)):
    t = store.get("tickets", "ticket_id", ticket_id)
    if not t: raise HTTPException(404, "Ticket not found")
    return t

@api.put("/tickets/{ticket_id}")
def update_ticket(ticket_id: str, body: TicketUpdate, user=Depends(STAFF)):
    changes = {k: v for k, v in body.model_dump().items() if v is not None}
    changes["updated_at"] = now()
    t = store.update("tickets", "ticket_id", ticket_id, changes)
    if not t: raise HTTPException(404, "Ticket not found")
    audit(user["sub"], "update_ticket", ticket_id); return t

@api.delete("/tickets/{ticket_id}")
def delete_ticket(ticket_id: str, user=Depends(require_role("admin"))):
    if not store.delete("tickets", "ticket_id", ticket_id): raise HTTPException(404, "Ticket not found")
    audit(user["sub"], "delete_ticket", ticket_id); return {"deleted": ticket_id}

@api.post("/ai/analyze")
def analyze(body: AnalyzeIn, user=Depends(current_user)):
    return {"classification": classify(body.complaint), "policies": search(body.complaint)}

@api.post("/ai/resolve")
def resolve(body: AnalyzeIn, user=Depends(current_user)):
    return run_workflow(body.complaint, body.customer_id, user["sub"])

@api.get("/ai/executions/{execution_id}")
def execution(execution_id: str, user=Depends(STAFF)):
    rows = [e for e in store.list("executions") if e["execution_id"] == execution_id]
    if not rows: raise HTTPException(404, "Execution not found")
    return {"execution_id": execution_id, "steps": rows}

@api.post("/knowledge/upload", status_code=201)
async def upload(file: UploadFile = File(...), user=Depends(STAFF)):
    if not file.filename.lower().endswith((".txt", ".pdf", ".md")):
        raise HTTPException(400, "Only .txt, .md and .pdf documents are supported")
    raw = await file.read()
    if len(raw) > 2_000_000: raise HTTPException(413, "File too large (2 MB limit)")
    if file.filename.lower().endswith(".pdf"):
        try:
            from pypdf import PdfReader
            text = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(raw)).pages)
        except Exception: raise HTTPException(400, "Could not read PDF text")
    else:
        text = raw.decode("utf-8", errors="ignore")
    doc = {"document_id": uid("doc-"), "title": file.filename, "source": file.filename, "content": text[:20000]}
    store.insert("documents", doc); audit(user["sub"], "knowledge_upload", doc["document_id"])
    return {k: doc[k] for k in ("document_id","title","source")}

@api.get("/knowledge/documents")
def documents(user=Depends(current_user)):
    return [{k: d[k] for k in ("document_id","title","source")} for d in store.list("documents")]

@api.delete("/knowledge/documents/{document_id}")
def delete_document(document_id: str, user=Depends(require_role("admin"))):
    if not store.delete("documents", "document_id", document_id): raise HTTPException(404, "Document not found")
    return {"deleted": document_id}

@api.post("/knowledge/search")
def knowledge_search(body: SearchIn, user=Depends(current_user)):
    return {"results": search(body.query, body.top_k)}

@api.get("/orders/{order_id}")
def get_order(order_id: str, user=Depends(current_user)):
    o = store.get("orders", "order_id", order_id)
    if not o: raise HTTPException(404, "Order not found")
    return o

@api.get("/orders/{order_id}/tracking")
def tracking(order_id: str, user=Depends(current_user)):
    o = store.get("orders", "order_id", order_id)
    if not o: raise HTTPException(404, "Order not found")
    return logistics.tracking(o)

@api.get("/approvals")
def approvals(user=Depends(STAFF)): return store.list("approvals")

def _decide(approval_id, decision, user):
    a = store.get("approvals", "approval_id", approval_id)
    if not a: raise HTTPException(404, "Approval not found")
    if a["approval_status"] != "pending": raise HTTPException(409, "Approval already decided")
    a = store.update("approvals", "approval_id", approval_id,
                     {"approval_status": decision, "approved_by": user["email"]})
    store.update("tickets", "ticket_id", a["ticket_id"],
                 {"status": "resolved" if decision == "approved" else "in_progress", "updated_at": now()})
    audit(user["sub"], f"approval_{decision}", approval_id)
    return a

@api.post("/approvals/{approval_id}/approve")
def approve(approval_id: str, user=Depends(STAFF)): return _decide(approval_id, "approved", user)

@api.post("/approvals/{approval_id}/reject")
def reject(approval_id: str, user=Depends(STAFF)): return _decide(approval_id, "rejected", user)

@api.get("/analytics/overview")
def analytics_overview(user=Depends(STAFF)):
    tickets = store.list("tickets"); approvals_rows = store.list("approvals")
    resolved = [t for t in tickets if t["status"] == "resolved"]
    return {"total_tickets": len(tickets),
            "open_tickets": len([t for t in tickets if t["status"] in ("open","in_progress")]),
            "resolved_tickets": len(resolved),
            "pending_approvals": len([a for a in approvals_rows if a["approval_status"] == "pending"]),
            "ai_resolution_rate": round(100*len(resolved)/len(tickets),1) if tickets else 0,
            "customers": len(store.list("customers")), "documents": len(store.list("documents")),
            "database_mode": store.mode}

@api.get("/analytics/tickets")
def analytics_tickets(user=Depends(STAFF)):
    tickets = store.list("tickets")
    return {"by_category": dict(Counter(t["category"] for t in tickets)),
            "by_priority": dict(Counter(t["priority"] for t in tickets)),
            "by_status": dict(Counter(t["status"] for t in tickets))}

@api.get("/analytics/agents")
def analytics_agents(user=Depends(STAFF)):
    rows = store.list("executions"); grouped = defaultdict(list)
    for r in rows: grouped[r["agent_name"]].append(r)
    return {name: {"runs": len(v), "failures": len([x for x in v if x["execution_status"]=="failed"]),
                   "avg_duration_ms": round(sum(x["execution_duration_ms"] for x in v)/len(v),1) if v else 0}
            for name, v in grouped.items()}

@api.get("/audit-logs")
def audit_logs(user=Depends(STAFF)): return list(reversed(store.list("audit_logs")))[:200]
