from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
import uuid
import time
import logging
from datetime import datetime, timezone

# Import enhanced modules
from enhanced_auth import (
    UserIdentity, require_identity, require_role, require_permission, 
    Roles, Permissions
)
from service_proxy import call_agents_next, call_assessment_service

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Interview Platform Gateway API", 
    version="2.0.0",
    description="Enhanced gateway API with comprehensive authentication, session management, and monitoring"
)

# Enhanced CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://app.aiinterview.com"],  # Add production URLs
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Request/Response Models
class Health(BaseModel):
    status: str
    timestamp: str
    version: str
    environment: str

class AgentRequest(BaseModel):
    session_id: Optional[str] = Field(None, description="Session ID for conversation continuity")
    role: str = Field(..., description="Target role (e.g., SRE, DevOps Engineer)")
    level: str = Field(..., description="Seniority level (junior, mid, senior, staff, principal)")
    user_message: str = Field(..., description="User's message/response")
    company_style: Optional[str] = Field(None, description="Company interview style")
    namespace: str = Field("global", description="Content namespace")
    top_k: int = Field(6, ge=1, le=20, description="Number of context items to retrieve")
    orchestrator: str = Field("enhanced", description="Orchestrator type")

class AgentResponse(BaseModel):
    question: str
    rationale: str
    phase: str
    agent_role: str
    session_id: str
    turn_id: str
    used_context: List[Dict[str, Any]]
    follow_up_questions: Optional[List[str]] = None
    hints: Optional[List[str]] = None
    progress: Dict[str, Any]

class SessionCreateRequest(BaseModel):
    role: str
    level: str
    company_style: Optional[str] = None
    namespace: str = "global"

class SessionResponse(BaseModel):
    session_id: str
    status: str
    created_at: str
    initial_question: str

class AssessmentRequest(BaseModel):
    session_id: str
    assessment_type: str = "final"

class UserProfileUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    profile_data: Optional[Dict[str, Any]] = None

# Error handling
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Enhanced error handling with logging"""
    logger.warning(f"HTTP {exc.status_code} on {request.url}: {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "path": str(request.url)
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions"""
    logger.error(f"Unexpected error on {request.url}: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "status_code": 500,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "path": str(request.url)
        }
    )

# Health and Status Endpoints
@app.get("/health", response_model=Health)
def health():
    """Enhanced health check"""
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "2.0.0",
        "environment": "development"  # Would come from env var
    }

@app.get("/v1/status")
def detailed_status(identity: UserIdentity = Depends(require_identity)):
    """Detailed system status for authenticated users"""
    return {
        "gateway": "healthy",
        "agents_service": "healthy",  # Would check actual service health
        "assessment_service": "healthy",
        "database": "healthy",
        "vector_store": "healthy",
        "user": identity.to_dict(),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

# User Management Endpoints
@app.get("/v1/user/profile")
def get_user_profile(identity: UserIdentity = Depends(require_identity)):
    """Get current user profile"""
    return {
        "user": identity.to_dict(),
        "profile_complete": bool(identity.email and identity.username),
        "permissions": identity.permissions,
        "roles": identity.roles
    }

@app.put("/v1/user/profile")
def update_user_profile(
    updates: UserProfileUpdate,
    identity: UserIdentity = Depends(require_identity)
):
    """Update user profile"""
    # In a real implementation, this would update the database
    logger.info(f"Profile update requested by {identity.user_id}: {updates.dict()}")
    
    return {
        "message": "Profile updated successfully",
        "updates_applied": updates.dict(exclude_unset=True),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

# Session Management Endpoints
@app.post("/v1/sessions", response_model=SessionResponse)
async def create_session(
    request: SessionCreateRequest,
    identity: UserIdentity = Depends(require_permission(Permissions.INTERVIEW_PARTICIPATE))
):
    """Create a new interview session"""
    session_id = str(uuid.uuid4())
    
    # Create initial agent request to get first question
    initial_request = {
        "session_id": session_id,
        "role": request.role,
        "level": request.level,
        "user_message": "Hello, I'm ready to start the interview.",
        "company_style": request.company_style,
        "namespace": request.namespace,
        "top_k": 6,
        "orchestrator": "enhanced",
        "_identity": identity.to_dict()
    }
    
    try:
        agent_response = await call_agents_next(initial_request)
        
        return {
            "session_id": session_id,
            "status": "active",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "initial_question": agent_response.get("question", "Welcome! Let's begin the interview.")
        }
    except Exception as e:
        logger.error(f"Failed to create session: {e}")
        raise HTTPException(status_code=500, detail="Failed to create interview session")

@app.get("/v1/sessions/{session_id}")
async def get_session(
    session_id: str,
    identity: UserIdentity = Depends(require_identity)
):
    """Get session details"""
    # In real implementation, would fetch from database and verify ownership
    return {
        "session_id": session_id,
        "user_id": identity.user_id,
        "status": "active",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "turn_count": 5,  # Would come from database
        "current_phase": "technical_basics"
    }

@app.get("/v1/sessions")
async def list_user_sessions(
    limit: int = 20,
    offset: int = 0,
    identity: UserIdentity = Depends(require_identity)
):
    """List user's interview sessions"""
    # In real implementation, would fetch from database
    return {
        "sessions": [
            {
                "session_id": f"session-{i}",
                "role": "SRE",
                "level": "senior",
                "status": "completed" if i % 2 == 0 else "active",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
            for i in range(limit)
        ],
        "total": 50,  # Would come from database count
        "limit": limit,
        "offset": offset
    }

# Enhanced Agent Interaction
@app.post("/v1/agent/next", response_model=AgentResponse)
async def v1_agent_next(
    req: AgentRequest, 
    identity: UserIdentity = Depends(require_permission(Permissions.INTERVIEW_PARTICIPATE))
):
    """Get next question from AI interviewer with enhanced session management"""
    start_time = time.time()
    
    try:
        # Generate session ID if not provided
        if not req.session_id:
            req.session_id = str(uuid.uuid4())
        
        # Prepare request payload
        payload = req.dict()
        payload["_identity"] = identity.to_dict()
        payload["_timestamp"] = datetime.now(timezone.utc).isoformat()
        
        # Call agents service
        response = await call_agents_next(payload)
        
        # Add performance metrics
        response["performance"] = {
            "response_time_ms": int((time.time() - start_time) * 1000),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        # Log interaction
        logger.info(f"Agent interaction completed for user {identity.user_id}, "
                   f"session {req.session_id}, response_time: {response['performance']['response_time_ms']}ms")
        
        return response
        
    except Exception as e:
        logger.error(f"Agent interaction failed for user {identity.user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get agent response")

# Assessment Endpoints
@app.post("/v1/assessments")
async def create_assessment(
    request: AssessmentRequest,
    identity: UserIdentity = Depends(require_permission(Permissions.INTERVIEW_PARTICIPATE))
):
    """Generate assessment for completed interview session"""
    try:
        # In real implementation, would fetch conversation from database
        assessment_payload = {
            "session_id": request.session_id,
            "user_id": identity.user_id,
            "assessment_type": request.assessment_type
        }
        
        assessment = await call_assessment_service(assessment_payload)
        
        logger.info(f"Assessment generated for session {request.session_id}, "
                   f"user {identity.user_id}")
        
        return assessment
        
    except Exception as e:
        logger.error(f"Assessment generation failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate assessment")

@app.get("/v1/assessments/{assessment_id}")
async def get_assessment(
    assessment_id: str,
    identity: UserIdentity = Depends(require_permission(Permissions.INTERVIEW_VIEW_RESULTS))
):
    """Get assessment details"""
    # In real implementation, would fetch from database and verify access
    return {
        "assessment_id": assessment_id,
        "session_id": "session-123",
        "overall_score": 0.75,
        "dimension_scores": {
            "technical": 0.8,
            "communication": 0.7,
            "problem_solving": 0.75,
            "confidence": 0.8
        },
        "recommendations": ["Continue to next round"],
        "created_at": datetime.now(timezone.utc).isoformat()
    }

# Admin Endpoints
@app.get("/v1/admin/users")
async def list_users(
    limit: int = 50,
    offset: int = 0,
    identity: UserIdentity = Depends(require_role(Roles.ADMIN))
):
    """List all users (admin only)"""
    return {
        "users": [],  # Would fetch from database
        "total": 0,
        "limit": limit,
        "offset": offset
    }

@app.get("/v1/admin/analytics")
async def get_analytics(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    identity: UserIdentity = Depends(require_role(Roles.ADMIN))
):
    """Get platform analytics (admin only)"""
    return {
        "total_users": 1250,
        "active_sessions": 45,
        "completed_interviews": 850,
        "average_session_duration_minutes": 28,
        "success_rate": 0.78,
        "period": {
            "start": start_date,
            "end": end_date
        }
    }

# Company Management (for enterprise features)
@app.get("/v1/company/settings")
async def get_company_settings(
    identity: UserIdentity = Depends(require_role(Roles.COMPANY_ADMIN))
):
    """Get company interview settings"""
    return {
        "company_id": identity.company_id,
        "interview_style": "Google SRE",
        "custom_content_enabled": True,
        "assessment_templates": ["technical", "behavioral", "system_design"],
        "integration_settings": {}
    }

@app.put("/v1/company/settings")
async def update_company_settings(
    settings: Dict[str, Any],
    identity: UserIdentity = Depends(require_role(Roles.COMPANY_ADMIN))
):
    """Update company interview settings"""
    return {
        "message": "Company settings updated successfully",
        "updated_settings": settings,
        "company_id": identity.company_id
    }


from fastapi import Response
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

REQ_COUNTER = Counter("app_requests_total", "Total HTTP requests", ["service", "path", "method"])
LATENCY = Histogram("app_request_latency_seconds", "Request latency", ["service", "path"])

@app.middleware("http")
async def metrics_middleware(request, call_next):
    import time
    start = time.time()
    response = await call_next(request)
    REQ_COUNTER.labels(service="gateway", path=request.url.path, method=request.method).inc()
    LATENCY.labels(service="gateway", path=request.url.path).observe(time.time()-start)
    return response

@app.get("/metrics")
def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
