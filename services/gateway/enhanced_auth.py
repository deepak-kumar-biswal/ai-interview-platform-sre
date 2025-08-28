"""Enhanced Authentication Module with Cognito Integration

This module provides comprehensive authentication for the AI Interview Platform.
Includes JWT validation, role-based access control, and Cognito integration.
"""

import os
import jwt
import requests
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional, Dict, Any
from functools import lru_cache
import logging

logger = logging.getLogger(__name__)

security = HTTPBearer()

COGNITO_USER_POOL_ID = os.getenv("COGNITO_USER_POOL_ID")
COGNITO_APP_CLIENT_ID = os.getenv("COGNITO_APP_CLIENT_ID") 
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
AUTH_MODE = os.getenv("AUTH_MODE", "cognito")  # cognito | passthrough | disabled

@lru_cache(maxsize=1)
def get_jwks():
    """Fetch JWKS from Cognito"""
    if not COGNITO_USER_POOL_ID:
        return None
    
    jwks_url = f"https://cognito-idp.{AWS_REGION}.amazonaws.com/{COGNITO_USER_POOL_ID}/.well-known/jwks.json"
    try:
        response = requests.get(jwks_url, timeout=10)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        logger.error(f"Failed to fetch JWKS: {e}")
        return None

def verify_cognito_token(token: str) -> Dict[str, Any]:
    """Verify Cognito JWT token"""
    try:
        # Get the key ID from token header
        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get('kid')
        
        if not kid:
            raise HTTPException(status_code=401, detail="Invalid token: missing kid")
        
        # Get JWKS and find matching key
        jwks = get_jwks()
        if not jwks:
            raise HTTPException(status_code=500, detail="Unable to verify token")
        
        key = None
        for k in jwks.get('keys', []):
            if k.get('kid') == kid:
                key = jwt.algorithms.RSAAlgorithm.from_jwk(k)
                break
        
        if not key:
            raise HTTPException(status_code=401, detail="Invalid token: key not found")
        
        # Verify token
        payload = jwt.decode(
            token,
            key,
            algorithms=['RS256'],
            audience=COGNITO_APP_CLIENT_ID,
            issuer=f"https://cognito-idp.{AWS_REGION}.amazonaws.com/{COGNITO_USER_POOL_ID}"
        )
        
        return payload
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")

class UserIdentity:
    """Enhanced user identity with roles and permissions"""
    def __init__(self, user_id: str, email: str, username: str, 
                 roles: list = None, permissions: list = None, 
                 company_id: Optional[str] = None):
        self.user_id = user_id
        self.email = email
        self.username = username
        self.roles = roles or []
        self.permissions = permissions or []
        self.company_id = company_id
    
    def has_role(self, role: str) -> bool:
        return role in self.roles
    
    def has_permission(self, permission: str) -> bool:
        return permission in self.permissions
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_id": self.user_id,
            "email": self.email,
            "username": self.username,
            "roles": self.roles,
            "permissions": self.permissions,
            "company_id": self.company_id
        }

def require_identity(credentials: HTTPAuthorizationCredentials = Depends(security)) -> UserIdentity:
    """Enhanced identity requirement with role-based access"""
    
    if AUTH_MODE == "disabled":
        return UserIdentity("dev-user", "dev@example.com", "dev-user", 
                          roles=["admin"], permissions=["all"])
    
    if AUTH_MODE == "passthrough":
        # Basic passthrough for development
        return UserIdentity("demo-user", "demo@example.com", "demo-user",
                          roles=["candidate"], permissions=["interview:participate"])
    
    # Full Cognito authentication
    token = credentials.credentials
    payload = verify_cognito_token(token)
    
    # Extract user information from Cognito claims
    user_id = payload.get("sub")
    email = payload.get("email")
    username = payload.get("cognito:username", email)
    
    # Extract custom attributes (roles, permissions, company)
    roles = payload.get("custom:roles", "").split(",") if payload.get("custom:roles") else ["candidate"]
    permissions = payload.get("custom:permissions", "").split(",") if payload.get("custom:permissions") else []
    company_id = payload.get("custom:company_id")
    
    return UserIdentity(user_id, email, username, roles, permissions, company_id)

def require_role(required_role: str):
    """Decorator to require specific role"""
    def role_checker(identity: UserIdentity = Depends(require_identity)) -> UserIdentity:
        if not identity.has_role(required_role) and not identity.has_role("admin"):
            raise HTTPException(
                status_code=403, 
                detail=f"Insufficient permissions. Required role: {required_role}"
            )
        return identity
    return role_checker

def require_permission(required_permission: str):
    """Decorator to require specific permission"""
    def permission_checker(identity: UserIdentity = Depends(require_identity)) -> UserIdentity:
        if not identity.has_permission(required_permission) and not identity.has_permission("all"):
            raise HTTPException(
                status_code=403,
                detail=f"Insufficient permissions. Required: {required_permission}"
            )
        return identity
    return permission_checker

# Role definitions for the platform
class Roles:
    ADMIN = "admin"
    INTERVIEWER = "interviewer"
    CANDIDATE = "candidate"
    COMPANY_ADMIN = "company_admin"
    HR = "hr"

# Permission definitions
class Permissions:
    ALL = "all"
    INTERVIEW_PARTICIPATE = "interview:participate"
    INTERVIEW_CONDUCT = "interview:conduct"
    INTERVIEW_VIEW_RESULTS = "interview:view_results"
    CONTENT_MANAGE = "content:manage"
    USER_MANAGE = "user:manage"
    ANALYTICS_VIEW = "analytics:view"
