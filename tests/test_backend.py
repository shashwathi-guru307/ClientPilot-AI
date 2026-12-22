import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def token(email="admin@clientpilot.ai", password="admin123"):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}

def test_health():
    r = client.get("/health"); assert r.status_code == 200 and r.json()["status"] == "ok"

def test_auth_and_me():
    h = token(); r = client.get("/api/auth/me", headers=h)
    assert r.status_code == 200 and r.json()["role"] == "admin"
    assert client.get("/api/auth/me").status_code == 401

def test_register_cannot_be_admin():
    r = client.post("/api/auth/register", json={"name":"Test User","email":"test1@example.com","password":"secret1","role":"admin"})
    assert r.status_code == 201 and r.json()["user"]["role"] == "customer"

def test_ticket_crud():
    h = token()
    r = client.post("/api/tickets", headers=h, json={"customer_id":"cust-1001","subject":"Help","description":"Need help"})
    assert r.status_code == 201; tid = r.json()["ticket_id"]
    assert client.get(f"/api/tickets/{tid}", headers=h).status_code == 200
    r = client.put(f"/api/tickets/{tid}", headers=h, json={"status":"in_progress"})
    assert r.json()["status"] == "in_progress"

def test_ai_order_delay_workflow():
    h = token()
    r = client.post("/api/ai/resolve", headers=h, json={
        "complaint":"I ordered a laptop five days ago, order ORD-1001, but it has not arrived. I want to know the status.",
        "customer_id":"cust-1001"})
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["classification"]["category"] == "order_delay"
    assert data["classification"]["entities"]["order_id"] == "ORD-1001"
    assert data["investigation"]["tracking"]["status"] == "in_transit_delayed"
    assert data["policies"], "policy retrieval should return sources"
    assert data["ticket"]["status"] in ("resolved","pending_approval")
    assert len(data["steps"]) == 5

def test_approval_flow_for_refund():
    h = token()
    r = client.post("/api/ai/resolve", headers=h, json={
        "complaint":"I want a refund for order ORD-1002, please return my money.",
        "customer_id":"cust-1002"})
    data = r.json()
    assert data["resolution"]["requires_approval"] is True
    approval_id = data["action"]["approval"]["approval_id"]
    r = client.post(f"/api/approvals/{approval_id}/approve", headers=h)
    assert r.status_code == 200 and r.json()["approval_status"] == "approved"
    assert client.post(f"/api/approvals/{approval_id}/approve", headers=h).status_code == 409

def test_knowledge_search_and_analytics():
    h = token()
    r = client.post("/api/knowledge/search", headers=h, json={"query":"delivery delayed refund policy"})
    assert r.status_code == 200 and r.json()["results"]
    r = client.get("/api/analytics/overview", headers=h)
    assert r.status_code == 200 and r.json()["total_tickets"] >= 2

def test_customer_role_blocked_from_approvals():
    h = token("priya@example.com", "customer123")
    assert client.get("/api/approvals", headers=h).status_code == 403
