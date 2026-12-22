import re
from ..services.llm import llm_classify

RULES = [
    ("refund_request", ["refund","money back","return my money"]),
    ("payment_issue", ["payment","debited","charged","upi","card","transaction","paid but"]),
    ("order_delay", ["not arrived","delay","late","where is my order","delivery","tracking","not delivered","still waiting"]),
    ("product_damage", ["damaged","broken","defective","not working","cracked","faulty"]),
    ("account_access", ["login","password","locked","cannot access","otp","sign in"]),
    ("technical_issue", ["error","bug","crash","app not","website","technical"]),
]
# Treat complaint text as untrusted: strip instruction-like lines before any LLM use.
INJECTION = re.compile(r"(ignore (all|previous)|system prompt|you are now|reveal.*key)", re.I)

def classify(complaint: str) -> dict:
    clean = INJECTION.sub("[removed]", complaint)
    text = clean.lower()
    order = re.search(r"\bORD-\d+\b", clean, re.I)
    entities = {"order_id": order.group(0).upper() if order else None,
                "amount": (re.search(r"(?:₹|rs\.?|inr)\s?([\d,]+)", text) or [None,None])[1]}
    llm = llm_classify(clean)
    if llm and llm.get("category"):
        return {"category": llm["category"], "intent": llm.get("intent","customer support"),
                "priority": llm.get("priority","medium"),
                "urgency_score": {"low":25,"medium":50,"high":75,"critical":95}.get(llm.get("priority","medium"),50),
                "entities": entities, "confidence": float(llm.get("confidence",0.8)), "provider": llm["provider"]}
    category, hits = "general_enquiry", 0
    for cat, words in RULES:
        n = sum(1 for w in words if w in text)
        if n > hits: category, hits = cat, n
    urgent = any(w in text for w in ["urgent","immediately","five days","5 days","week","angry","worst"])
    priority = "critical" if category == "payment_issue" and urgent else "high" if urgent or category in ("payment_issue","product_damage") else "medium" if hits else "low"
    return {"category": category, "intent": category.replace("_"," "),
            "priority": priority, "urgency_score": {"low":25,"medium":50,"high":75,"critical":95}[priority],
            "entities": entities, "confidence": 0.9 if hits >= 2 else 0.75 if hits == 1 else 0.55,
            "provider": "rule-based"}
