# API Documentation
Interactive Swagger UI: `GET /docs` on the backend. Health: `GET /health`.

| Method | Path | Notes |
|---|---|---|
| POST | /api/auth/register | role customer/agent only |
| POST | /api/auth/login | returns JWT |
| GET | /api/auth/me | current user |
| GET/POST | /api/customers | staff only |
| GET | /api/customers/{id} | staff only |
| POST/GET | /api/tickets | filter status/category, pagination |
| GET/PUT/DELETE | /api/tickets/{id} | delete = admin |
| POST | /api/ai/analyze | classification + policy matches |
| POST | /api/ai/resolve | full agent workflow, creates ticket |
| GET | /api/ai/executions/{id} | per-agent step records |
| POST | /api/knowledge/upload | .txt/.md/.pdf, 2 MB limit |
| GET/DELETE | /api/knowledge/documents[/{id}] | |
| POST | /api/knowledge/search | RAG policy search |
| GET | /api/orders/{id} | |
| GET | /api/orders/{id}/tracking | mock logistics |
| GET | /api/approvals | staff only |
| POST | /api/approvals/{id}/approve | staff only |
| POST | /api/approvals/{id}/reject | staff only |
| GET | /api/analytics/overview | KPIs from stored data |
| GET | /api/analytics/tickets | category/priority/status counts |
| GET | /api/analytics/agents | runs, failures, avg duration |
| GET | /api/audit-logs | staff only |
