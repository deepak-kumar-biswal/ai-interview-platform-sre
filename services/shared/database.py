"""Database Models and Session Management

SQLAlchemy models for the AI Interview Platform with comprehensive
session management, user tracking, and interview analytics.
"""

from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Float, Boolean, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.dialects.postgresql import UUID, ARRAY
import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
import json

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    cognito_user_id = Column(String(128), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(100), nullable=False)
    first_name = Column(String(100))
    last_name = Column(String(100))
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id"), nullable=True)
    roles = Column(ARRAY(String), default=["candidate"])
    permissions = Column(ARRAY(String), default=[])
    profile_data = Column(JSON, default=dict)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    company = relationship("Company", back_populates="users")
    interview_sessions = relationship("InterviewSession", back_populates="user")
    assessments = relationship("Assessment", back_populates="user")
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "cognito_user_id": self.cognito_user_id,
            "email": self.email,
            "username": self.username,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "company_id": str(self.company_id) if self.company_id else None,
            "roles": self.roles,
            "permissions": self.permissions,
            "profile_data": self.profile_data,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }

class Company(Base):
    __tablename__ = "companies"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, unique=True)
    domain = Column(String(100), unique=True)  # e.g., "google.com"
    interview_style = Column(String(100))  # "Google SRE", "AWS", etc.
    settings = Column(JSON, default=dict)
    subscription_tier = Column(String(50), default="basic")  # basic, premium, enterprise
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    users = relationship("User", back_populates="company")
    interview_sessions = relationship("InterviewSession", back_populates="company")

class InterviewSession(Base):
    __tablename__ = "interview_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    company_id = Column(UUID(as_uuid=True), ForeignKey("companies.id"), nullable=True, index=True)
    role = Column(String(100), nullable=False)  # "SRE", "DevOps Engineer", etc.
    level = Column(String(50), nullable=False)  # "junior", "senior", "staff", etc.
    company_style = Column(String(100))  # "Google SRE", "AWS", etc.
    namespace = Column(String(100), default="global")
    current_phase = Column(String(50), default="introduction")
    status = Column(String(50), default="active")  # active, completed, abandoned
    session_state = Column(JSON, default=dict)
    metadata = Column(JSON, default=dict)
    started_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    user = relationship("User", back_populates="interview_sessions")
    company = relationship("Company", back_populates="interview_sessions")
    conversation_turns = relationship("ConversationTurn", back_populates="session", cascade="all, delete-orphan")
    assessments = relationship("Assessment", back_populates="session")
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "user_id": str(self.user_id),
            "company_id": str(self.company_id) if self.company_id else None,
            "role": self.role,
            "level": self.level,
            "company_style": self.company_style,
            "namespace": self.namespace,
            "current_phase": self.current_phase,
            "status": self.status,
            "session_state": self.session_state,
            "metadata": self.metadata,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }

class ConversationTurn(Base):
    __tablename__ = "conversation_turns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("interview_sessions.id"), nullable=False, index=True)
    turn_number = Column(Integer, nullable=False)
    user_message = Column(Text, nullable=False)
    agent_response = Column(Text, nullable=False)
    agent_role = Column(String(50), nullable=False)  # interviewer, technical_judge, etc.
    phase = Column(String(50), nullable=False)
    confidence_score = Column(Float, default=0.0)
    context_used = Column(JSON, default=list)
    follow_up_questions = Column(ARRAY(String), default=list)
    hints = Column(ARRAY(String), default=list)
    metadata = Column(JSON, default=dict)
    latency_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    session = relationship("InterviewSession", back_populates="conversation_turns")
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "session_id": str(self.session_id),
            "turn_number": self.turn_number,
            "user_message": self.user_message,
            "agent_response": self.agent_response,
            "agent_role": self.agent_role,
            "phase": self.phase,
            "confidence_score": self.confidence_score,
            "context_used": self.context_used,
            "follow_up_questions": self.follow_up_questions,
            "hints": self.hints,
            "metadata": self.metadata,
            "latency_ms": self.latency_ms,
            "created_at": self.created_at.isoformat()
        }

class Assessment(Base):
    __tablename__ = "assessments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("interview_sessions.id"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    assessment_type = Column(String(50), default="final")  # final, intermediate, phase_based
    
    # Core assessment scores (0.0 to 1.0)
    technical_score = Column(Float, default=0.0)
    communication_score = Column(Float, default=0.0)
    problem_solving_score = Column(Float, default=0.0)
    confidence_score = Column(Float, default=0.0)
    overall_score = Column(Float, default=0.0)
    
    # Detailed breakdown
    technical_breakdown = Column(JSON, default=dict)  # {"fundamentals": 0.8, "system_design": 0.7}
    strengths = Column(ARRAY(String), default=list)
    areas_for_improvement = Column(ARRAY(String), default=list)
    
    # Recommendations
    recommendations = Column(Text, nullable=True)
    next_steps = Column(ARRAY(String), default=list)
    
    # Assessment metadata
    assessment_data = Column(JSON, default=dict)
    model_version = Column(String(50), default="v1.0")
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    session = relationship("InterviewSession", back_populates="assessments")
    user = relationship("User", back_populates="assessments")
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "session_id": str(self.session_id),
            "user_id": str(self.user_id),
            "assessment_type": self.assessment_type,
            "technical_score": self.technical_score,
            "communication_score": self.communication_score,
            "problem_solving_score": self.problem_solving_score,
            "confidence_score": self.confidence_score,
            "overall_score": self.overall_score,
            "technical_breakdown": self.technical_breakdown,
            "strengths": self.strengths,
            "areas_for_improvement": self.areas_for_improvement,
            "recommendations": self.recommendations,
            "next_steps": self.next_steps,
            "assessment_data": self.assessment_data,
            "model_version": self.model_version,
            "created_at": self.created_at.isoformat()
        }

class ContentBank(Base):
    __tablename__ = "content_banks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    namespace = Column(String(100), nullable=False, index=True)
    content_type = Column(String(50), nullable=False)  # question, scenario, context
    role = Column(String(100), nullable=False)
    level = Column(String(50), nullable=False)
    company_style = Column(String(100), nullable=True)
    phase = Column(String(50), nullable=True)
    
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    difficulty_level = Column(Integer, default=1)  # 1-5
    tags = Column(ARRAY(String), default=list)
    metadata = Column(JSON, default=dict)
    
    is_active = Column(Boolean, default=True)
    created_by = Column(UUID(as_uuid=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "namespace": self.namespace,
            "content_type": self.content_type,
            "role": self.role,
            "level": self.level,
            "company_style": self.company_style,
            "phase": self.phase,
            "title": self.title,
            "content": self.content,
            "difficulty_level": self.difficulty_level,
            "tags": self.tags,
            "metadata": self.metadata,
            "is_active": self.is_active,
            "created_by": str(self.created_by) if self.created_by else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }

class Analytics(Base):
    __tablename__ = "analytics"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_type = Column(String(100), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    session_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    company_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    
    # Event data
    event_data = Column(JSON, default=dict)
    
    # Metrics
    duration_ms = Column(Integer, nullable=True)
    success = Column(Boolean, nullable=True)
    
    # Context
    user_agent = Column(String(500), nullable=True)
    ip_address = Column(String(45), nullable=True)  # IPv6 compatible
    timestamp = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "event_type": self.event_type,
            "user_id": str(self.user_id) if self.user_id else None,
            "session_id": str(self.session_id) if self.session_id else None,
            "company_id": str(self.company_id) if self.company_id else None,
            "event_data": self.event_data,
            "duration_ms": self.duration_ms,
            "success": self.success,
            "user_agent": self.user_agent,
            "ip_address": self.ip_address,
            "timestamp": self.timestamp.isoformat()
        }

# Database utility functions
class DatabaseManager:
    """Database management utilities"""
    
    def __init__(self, database_url: str):
        self.engine = create_engine(database_url, echo=False)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
    
    def create_tables(self):
        """Create all tables"""
        Base.metadata.create_all(bind=self.engine)
    
    def get_session(self):
        """Get database session"""
        return self.SessionLocal()
    
    def drop_tables(self):
        """Drop all tables (for testing)"""
        Base.metadata.drop_all(bind=self.engine)

# Session management utilities
from sqlalchemy.orm import Session
from contextlib import contextmanager

@contextmanager
def get_db_session(db_manager: DatabaseManager):
    """Context manager for database sessions"""
    session = db_manager.get_session()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()

# Repository pattern for data access
class UserRepository:
    """User data access layer"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def create_user(self, user_data: Dict[str, Any]) -> User:
        user = User(**user_data)
        self.session.add(user)
        self.session.flush()
        return user
    
    def get_user_by_cognito_id(self, cognito_user_id: str) -> Optional[User]:
        return self.session.query(User).filter(User.cognito_user_id == cognito_user_id).first()
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        return self.session.query(User).filter(User.email == email).first()
    
    def update_user(self, user_id: uuid.UUID, updates: Dict[str, Any]) -> Optional[User]:
        user = self.session.query(User).filter(User.id == user_id).first()
        if user:
            for key, value in updates.items():
                setattr(user, key, value)
            user.updated_at = datetime.now(timezone.utc)
            self.session.flush()
        return user

class InterviewSessionRepository:
    """Interview session data access layer"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def create_session(self, session_data: Dict[str, Any]) -> InterviewSession:
        interview_session = InterviewSession(**session_data)
        self.session.add(interview_session)
        self.session.flush()
        return interview_session
    
    def get_session(self, session_id: uuid.UUID) -> Optional[InterviewSession]:
        return self.session.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    
    def get_user_sessions(self, user_id: uuid.UUID, limit: int = 50) -> List[InterviewSession]:
        return (self.session.query(InterviewSession)
                .filter(InterviewSession.user_id == user_id)
                .order_by(InterviewSession.created_at.desc())
                .limit(limit)
                .all())
    
    def update_session(self, session_id: uuid.UUID, updates: Dict[str, Any]) -> Optional[InterviewSession]:
        interview_session = self.session.query(InterviewSession).filter(InterviewSession.id == session_id).first()
        if interview_session:
            for key, value in updates.items():
                setattr(interview_session, key, value)
            interview_session.updated_at = datetime.now(timezone.utc)
            self.session.flush()
        return interview_session
    
    def add_conversation_turn(self, session_id: uuid.UUID, turn_data: Dict[str, Any]) -> ConversationTurn:
        # Get current turn count for this session
        turn_count = (self.session.query(ConversationTurn)
                     .filter(ConversationTurn.session_id == session_id)
                     .count())
        
        turn_data['session_id'] = session_id
        turn_data['turn_number'] = turn_count + 1
        
        turn = ConversationTurn(**turn_data)
        self.session.add(turn)
        self.session.flush()
        return turn

class AssessmentRepository:
    """Assessment data access layer"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def create_assessment(self, assessment_data: Dict[str, Any]) -> Assessment:
        assessment = Assessment(**assessment_data)
        self.session.add(assessment)
        self.session.flush()
        return assessment
    
    def get_session_assessments(self, session_id: uuid.UUID) -> List[Assessment]:
        return (self.session.query(Assessment)
                .filter(Assessment.session_id == session_id)
                .order_by(Assessment.created_at.desc())
                .all())
    
    def get_user_assessments(self, user_id: uuid.UUID, limit: int = 20) -> List[Assessment]:
        return (self.session.query(Assessment)
                .filter(Assessment.user_id == user_id)
                .order_by(Assessment.created_at.desc())
                .limit(limit)
                .all())
