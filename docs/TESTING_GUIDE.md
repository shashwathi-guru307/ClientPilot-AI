# Testing Guide
Backend (Pytest + FastAPI TestClient):
```bash
cd backend
pip install -r requirements.txt
python -m pytest ../tests -q
```
Coverage: health, auth + role guard, register-cannot-be-admin, ticket CRUD,
AI order-delay workflow end-to-end, refund approval flow, knowledge search, analytics.
Frontend: `cd frontend && npm run build` must pass. Playwright E2E is a planned extension.
Manual demo: login as admin, run the ORD-1001 complaint in AI Workspace,
then a refund complaint and approve it in Approvals.
