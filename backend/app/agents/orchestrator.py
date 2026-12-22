"""LangGraph-style agent workflow: classify -> retrieve -> investigate -> resolve -> act,
with conditional escalation/approval. Implemented as an explicit state pipeline so it runs
with zero external keys; each node is a separate agent module that can be wrapped in
LangGraph nodes unchanged."""
from ..database.store import store, now, uid
from .classification import classify
from .retrieval import search
from .investigation import investigate
from .resolution import recommend
from .action import execute
from .monitoring import StepTimer, audit

def run_workflow(complaint: str, customer_id: str, user_id: str = "system") -> dict:
    execution_id = uid("EXE-")
    steps = []
    with StepTimer(execution_id, "classification-agent"):
        classification = classify(complaint)
    steps.append({"agent":"Classification Agent","status":"success","output":classification})
    with StepTimer(execution_id, "retrieval-agent"):
        policies = search(complaint + " " + classification["category"].replace("_"," "))
    steps.append({"agent":"Retrieval Agent","status":"success","output":{"policies":policies}})
    with StepTimer(execution_id, "investigation-agent"):
        investigation = investigate(classification, customer_id)
    steps.append({"agent":"Investigation Agent","status":"success","output":investigation})
    with StepTimer(execution_id, "resolution-agent"):
        resolution = recommend(classification, investigation, policies)
    steps.append({"agent":"Resolution Agent","status":"success","output":resolution})
    ticket = {"ticket_id": uid("TKT-"), "customer_id": customer_id,
              "subject": complaint[:80], "description": complaint,
              "category": classification["category"], "priority": classification["priority"],
              "status": "open", "assigned_agent": "ai-orchestrator",
              "resolution": resolution["resolution"], "created_at": now(), "updated_at": now()}
    store.insert("tickets", ticket)
    with StepTimer(execution_id, "action-agent"):
        action = execute(ticket, resolution)
    steps.append({"agent":"Action Agent","status":"success","output":action})
    ticket = store.get("tickets", "ticket_id", ticket["ticket_id"])
    audit(user_id, "ai_resolve", ticket["ticket_id"], execution_id)
    return {"execution_id": execution_id, "ticket": ticket, "classification": classification,
            "policies": policies, "investigation": investigation, "resolution": resolution,
            "action": action, "steps": steps}
