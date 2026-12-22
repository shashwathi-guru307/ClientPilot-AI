import datetime, jwt, bcrypt
from fastapi import Depends, HTTPException, Header
from .config import JWT_SECRET

def hash_password(p: str) -> str:
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()

def verify_password(p: str, h: str) -> bool:
    try: return bcrypt.checkpw(p.encode(), h.encode())
    except Exception: return False

def make_token(user: dict) -> str:
    payload = {"sub": user["user_id"], "email": user["email"], "role": user["role"],
               "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=12)}
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

def current_user(authorization: str = Header(default="")):
    if not authorization.startswith("Bearer "):
        raise HTTPException(401, "Missing bearer token")
    try:
        return jwt.decode(authorization[7:], JWT_SECRET, algorithms=["HS256"])
    except Exception:
        raise HTTPException(401, "Invalid or expired token")

def require_role(*roles):
    def dep(user=Depends(current_user)):
        if user["role"] not in roles:
            raise HTTPException(403, "Insufficient role")
        return user
    return dep
