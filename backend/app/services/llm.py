"""Optional LLM providers, tried in order: Gemini -> Groq -> Ollama.

Each provider fails gracefully to the next; if all are unavailable the caller
uses the rule-based classifier. Secrets come only from environment variables
and are never logged."""
import json, httpx
from ..core.config import (GEMINI_API_KEY, GEMINI_MODEL, GROQ_API_KEY, GROQ_MODEL,
                           OLLAMA_BASE_URL, OLLAMA_MODEL)

def _prompt(complaint: str) -> str:
    return ("Classify this customer complaint. Reply ONLY with JSON: "
      '{"category":"order_delay|payment_issue|refund_request|product_damage|account_access|technical_issue|general_enquiry",'
      '"intent":"short intent","priority":"low|medium|high|critical","confidence":0.0}\nComplaint: '
      + complaint[:2000])

def _gemini(prompt: str):
    r = httpx.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
        headers={"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"},
        json={"contents": [{"parts": [{"text": prompt}]}],
              "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}},
        timeout=20)
    r.raise_for_status()
    text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
    data = json.loads(text); data["provider"] = "gemini"; return data

def _groq(prompt: str):
    r = httpx.post("https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
        json={"model": GROQ_MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0},
        timeout=20)
    r.raise_for_status()
    data = json.loads(r.json()["choices"][0]["message"]["content"])
    data["provider"] = "groq"; return data

def _ollama(prompt: str):
    r = httpx.post(f"{OLLAMA_BASE_URL.rstrip('/')}/api/generate",
        json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False, "format": "json"}, timeout=30)
    r.raise_for_status()
    data = json.loads(r.json()["response"]); data["provider"] = "ollama"; return data

def llm_classify(complaint: str):
    prompt = _prompt(complaint)
    providers = []
    if GEMINI_API_KEY: providers.append(_gemini)
    if GROQ_API_KEY: providers.append(_groq)
    if OLLAMA_BASE_URL: providers.append(_ollama)
    for provider in providers:
        try:
            data = provider(prompt)
            if data and data.get("category"):
                return data
        except Exception:
            continue  # graceful fallback to next provider / rule-based
    return None
