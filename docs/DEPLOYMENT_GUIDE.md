# Deployment Guide
## Backend on Render
- New Web Service from this repo, root directory `backend`.
- Build: `pip install -r requirements.txt`
- Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Env: JWT_SECRET, GEMINI_API_KEY, GEMINI_MODEL=gemini-2.5-flash, MONGODB_URI, CORS_ORIGINS=https://<your-app>.vercel.app
## Frontend on Vercel
- Import repo, root directory `frontend`, framework Vite.
- Env: VITE_API_URL=https://<your-backend>.onrender.com
## MongoDB Atlas
- Free cluster, database user, network access, copy connection string into MONGODB_URI (backend env only).
## Docker (local)
`docker compose up --build`
Never commit .env files or API keys. Verify /health and the dashboard after deploying.
