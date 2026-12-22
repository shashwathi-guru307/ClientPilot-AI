from pydantic import BaseModel, Field
from typing import Optional

class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str
    password: str = Field(min_length=6, max_length=72)
    role: str = "customer"

class LoginIn(BaseModel):
    email: str
    password: str

class CustomerIn(BaseModel):
    name: str; email: str; phone: str = ""

class TicketIn(BaseModel):
    customer_id: str; subject: str; description: str
    category: str = "general_enquiry"; priority: str = "medium"

class TicketUpdate(BaseModel):
    status: Optional[str] = None; priority: Optional[str] = None
    assigned_agent: Optional[str] = None; resolution: Optional[str] = None

class AnalyzeIn(BaseModel):
    complaint: str = Field(min_length=5, max_length=4000)
    customer_id: str = "cust-1001"

class SearchIn(BaseModel):
    query: str; top_k: int = 3

class ClassificationOut(BaseModel):
    category: str; intent: str; priority: str; urgency_score: int
    entities: dict; confidence: float; provider: str
