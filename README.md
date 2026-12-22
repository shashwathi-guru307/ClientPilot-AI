# ClientPilot AI 💜

**Agentic Customer Operations & Incident Resolution Platform** — converts customer complaints into
investigated, traceable and actionable resolutions using AI agents, business data and external APIs.
Built as a Forward Deployed Engineer portfolio project: not a chatbot, not basic CRUD.

## Example flow
> "I ordered a laptop five days ago, order ORD-1001, but it has not arrived."

1. **Classification Agent** identifies `order_delay`, extracts `ORD-1001`, sets priority.
2. **Retrieval Agent** finds the Delivery Delay Policy (RAG, with source references).
3. **Investigation Agent** verifies the customer, order, payment and mock logistics tracking.
4. **Resolution Agent** recommends a policy-grounded resolution with confidence — it never invents refunds or policies.
5. **Action Agent** notifies the customer, or requests **human approval** for sensitive/financial actions.
6. **Monitoring/Audit** records every step under one traceable `execution_id`.

## Architecture
```mermaid
flowchart TD
  FE[React + Vite Dashboard] --> API[FastAPI Backend]
  API --> AUTH[JWT Auth + Role Checks]
  AUTH --> ORCH[Agent Orchestrator]
  ORCH --> C[Classification Agent]
  ORCH --> R[Retrieval Agent - RAG]
  ORCH --> I[Investigation Agent]
  ORCH --> RES[Resolution Agent]
  ORCH --> A[Action Agent]
  A --> H[Human Approval Centre]
  ORCH --> M[Monitoring + Audit Logs]
  I --> LOG[Mock Logistics API]
  I --> ORD[Mock Order API]
  R --> KB[(Policy Documents)]
  API --> DB[(MongoDB Atlas or in-memory demo store)]
  C -. optional .-> LLM[Gemini API / Groq / Ollama]
```

## Tech stack
| Area | Technology |
|---|---|
| Frontend | React, Vite, JavaScript, Axios, Recharts, custom enterprise CSS |
| Backend | Python, FastAPI, Pydantic, REST, Swagger/OpenAPI |
| AI | Gemini API (primary, optional), Groq (optional), Ollama (optional), rule-based fallback, agent pipeline |
| Retrieval | TF-IDF semantic search over policy docs (ChromaDB-ready interface) |
| Database | MongoDB Atlas via `MONGODB_URI`, seeded in-memory demo store otherwise |
| Auth | JWT + bcrypt, role-based access (admin / agent / customer) |
| Testing | Pytest (backend), Vite production build (frontend) |
| Deployment | Docker, Docker Compose, Vercel (frontend) + Render (backend) |

## Agents
| Agent | Responsibility |
|---|---|
| Classification | Intent, category, entities (order ID, amount), urgency/priority, structured output |
| Retrieval | Policy search with source excerpts; never invents policy |
| Investigation | Customer/order verification, payment + tracking checks via mock APIs |
| Resolution | Policy-grounded recommendation, confidence, escalation decision |
| Action | Ticket updates, simulated notifications, approval requests for sensitive actions |
| Monitoring | Execution IDs, per-agent durations, failures, audit history |

## Quick start
Backend:
```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Frontend (new terminal):
```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
```
Demo login: **admin@clientpilot.ai / admin123** (agent@clientpilot.ai / agent123,
priya@example.com / customer123). API docs: http://localhost:8000/docs

## Environment
Copy `.env.example`. Set `GEMINI_API_KEY` (from Google AI Studio) to enable Gemini classification — provider order is Gemini -> Groq -> Ollama -> rule-based fallback. `GEMINI_MODEL` defaults to `gemini-2.5-flash` and `MONGODB_URI`
to use MongoDB Atlas; without them the app runs fully in demo mode. **Never commit `.env` or keys.**

## Tests
```bash
cd backend && python -m pytest ../tests -q
cd frontend && npm run build
```

## Docker
```bash
docker compose up --build   # frontend :5173, backend :8000
```

## Deployment
Frontend on Vercel (`frontend/`, set `VITE_API_URL`), backend on Render
(`uvicorn app.main:app --host 0.0.0.0 --port $PORT`). See `docs/DEPLOYMENT_GUIDE.md`.

## Docs
`docs/SYSTEM_ARCHITECTURE.md` · `docs/API_DOCUMENTATION.md` ·
`docs/DATABASE_SCHEMA.md` · `docs/TESTING_GUIDE.md` · `docs/DEPLOYMENT_GUIDE.md`

## Future improvements
LangGraph node wiring, ChromaDB persistence, real logistics/email providers,
WebSocket live agent streaming, multi-business tenancy, Playwright E2E suite.
