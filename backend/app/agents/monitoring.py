import time
from ..database.store import store, now, uid

def audit(user_id, action, resource, execution_id=""):
    store.insert("audit_logs", {"log_id": uid("LOG-"), "user_id": user_id, "action": action,
                                "resource": resource, "timestamp": now(), "execution_id": execution_id})

class StepTimer:
    def __init__(self, execution_id, agent):
        self.execution_id, self.agent = execution_id, agent
    def __enter__(self): self.t0 = time.time(); return self
    def __exit__(self, exc_type, exc, tb):
        store.insert("executions", {"execution_id": self.execution_id, "ticket_id": "",
            "agent_name": self.agent, "execution_status": "failed" if exc else "success",
            "execution_duration_ms": round((time.time()-self.t0)*1000, 1),
            "error_details": str(exc) if exc else "", "created_at": now()})
        return False
