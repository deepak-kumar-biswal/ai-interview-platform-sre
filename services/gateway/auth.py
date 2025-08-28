import os
from fastapi import Request, HTTPException

AUTH_MODE = os.getenv("AUTH_MODE", "alb")  # alb | jwt | passthrough

# For ALB + Cognito, the ALB injects x-amzn-oidc-identity and x-amzn-oidc-data headers.
def _alb_identity(req: Request):
    user = req.headers.get("x-amzn-oidc-identity")
    if not user:
        raise HTTPException(status_code=401, detail="Missing ALB OIDC identity")
    return {"sub": user}

# JWT verification stub (optional): use python-jose to verify against Cognito JWKS.
def _jwt_identity(req: Request):
    auth = req.headers.get("authorization","")
    if not auth.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = auth.split(" ",1)[1]
    # TODO: verify token using python-jose and Cognito JWKS URL
    # For template, we pass through.
    return {"sub": "jwt-user", "token": token}

async def require_identity(request: Request):
    if AUTH_MODE == "passthrough":
        return {"sub": "dev-user"}
    if AUTH_MODE == "alb":
        return _alb_identity(request)
    if AUTH_MODE == "jwt":
        return _jwt_identity(request)
    raise HTTPException(status_code=500, detail="Invalid AUTH_MODE")
