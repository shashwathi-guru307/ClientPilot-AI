import logging, time
from collections import defaultdict, deque
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from .api.router import api
from .core.config import CORS_ORIGINS
from .database.store import store

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("clientpilot")
app = FastAPI(title="ClientPilot AI", version="1.0.0",
              description="Agentic Customer Operations & Incident Resolution Platform")
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])
_hits = defaultdict(deque)

@app.middleware("http")
async def guard(request: Request, call_next):
    start = time.time()
    ip = request.client.host if request.client else "unknown"
    window = _hits[ip]
    while window and window[0] < start - 60: window.popleft()
    if len(window) > 240:
        return JSONResponse({"detail": "Rate limit exceeded"}, status_code=429)
    window.append(start)
    response = await call_next(request)
    log.info("%s %s %s %.1fms", request.method, request.url.path, response.status_code, (time.time()-start)*1000)
    return response

@app.get("/health")
def health(): return {"status": "ok", "service": "ClientPilot AI", "database_mode": store.mode}

@app.get("/")
def root(): return {"service": "ClientPilot AI", "docs": "/docs", "health": "/health"}

app.include_router(api)
