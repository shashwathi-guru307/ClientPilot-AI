import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.services import llm

class FakeResp:
    def __init__(self, payload): self._payload = payload
    def raise_for_status(self): pass
    def json(self): return self._payload

def _gemini_payload():
    body = json.dumps({"category": "order_delay", "intent": "track order",
                       "priority": "high", "confidence": 0.9})
    return {"candidates": [{"content": {"parts": [{"text": body}]}}]}

def test_gemini_first(monkeypatch):
    calls = []
    def fake_post(url, **kw):
        calls.append((url, kw.get("headers", {})))
        return FakeResp(_gemini_payload())
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(llm, "GROQ_API_KEY", "test-key")
    monkeypatch.setattr(llm.httpx, "post", fake_post)
    data = llm.llm_classify("My order ORD-1001 is late")
    assert data["provider"] == "gemini" and data["category"] == "order_delay"
    assert "generativelanguage.googleapis.com" in calls[0][0]
    assert calls[0][1].get("x-goog-api-key") == "test-key"
    assert len(calls) == 1  # Groq not called

def test_gemini_failure_falls_back_to_groq(monkeypatch):
    def fake_post(url, **kw):
        if "generativelanguage" in url:
            raise RuntimeError("gemini down")
        body = json.dumps({"category": "refund_request", "intent": "refund",
                           "priority": "medium", "confidence": 0.8})
        return FakeResp({"choices": [{"message": {"content": body}}]})
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(llm, "GROQ_API_KEY", "test-key")
    monkeypatch.setattr(llm, "OLLAMA_BASE_URL", "")
    monkeypatch.setattr(llm.httpx, "post", fake_post)
    data = llm.llm_classify("I want a refund")
    assert data["provider"] == "groq" and data["category"] == "refund_request"

def test_no_providers_returns_none(monkeypatch):
    monkeypatch.setattr(llm, "GEMINI_API_KEY", "")
    monkeypatch.setattr(llm, "GROQ_API_KEY", "")
    monkeypatch.setattr(llm, "OLLAMA_BASE_URL", "")
    assert llm.llm_classify("anything") is None
