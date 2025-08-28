"""Enhanced Agent Orchestration System

This module provides advanced multi-agent orchestration for interview scenarios.
Includes conversation state management, dynamic question generation, and
company-specific interview flow management.
"""

import json
import uuid
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import asyncio
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)

class InterviewPhase(Enum):
    INTRODUCTION = "introduction"
    TECHNICAL_BASICS = "technical_basics"
    SYSTEM_DESIGN = "system_design"
    INCIDENT_RESPONSE = "incident_response"
    BEHAVIORAL = "behavioral"
    WRAP_UP = "wrap_up"

class AgentRole(Enum):
    INTERVIEWER = "interviewer"
    TECHNICAL_JUDGE = "technical_judge"
    MENTOR_COACH = "mentor_coach"
    COMPANY_SPECIALIST = "company_specialist"

@dataclass
class ConversationTurn:
    id: str
    timestamp: datetime
    user_message: str
    agent_response: str
    agent_role: AgentRole
    phase: InterviewPhase
    confidence_score: float
    context_used: List[Dict[str, Any]]
    follow_up_questions: List[str] = None
    hints: List[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            'timestamp': self.timestamp.isoformat(),
            'agent_role': self.agent_role.value,
            'phase': self.phase.value
        }

@dataclass
class InterviewSession:
    id: str
    user_id: str
    role: str
    level: str
    company_style: Optional[str]
    namespace: str
    current_phase: InterviewPhase
    turns: List[ConversationTurn]
    session_state: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'user_id': self.user_id,
            'role': self.role,
            'level': self.level,
            'company_style': self.company_style,
            'namespace': self.namespace,
            'current_phase': self.current_phase.value,
            'turns': [turn.to_dict() for turn in self.turns],
            'session_state': self.session_state,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

class EnhancedOrchestrator:
    """Advanced orchestrator with multi-agent coordination and state management"""
    
    def __init__(self, bedrock_chat, retrieve_ctx, session_store=None):
        self.bedrock_chat = bedrock_chat
        self.retrieve_ctx = retrieve_ctx
        self.session_store = session_store or {}
        
        # Define interview flow phases with question counts
        self.phase_config = {
            InterviewPhase.INTRODUCTION: {"min_questions": 1, "max_questions": 2},
            InterviewPhase.TECHNICAL_BASICS: {"min_questions": 3, "max_questions": 5},
            InterviewPhase.SYSTEM_DESIGN: {"min_questions": 2, "max_questions": 4},
            InterviewPhase.INCIDENT_RESPONSE: {"min_questions": 2, "max_questions": 3},
            InterviewPhase.BEHAVIORAL: {"min_questions": 1, "max_questions": 2},
            InterviewPhase.WRAP_UP: {"min_questions": 1, "max_questions": 1}
        }
        
        # Company-specific interview styles
        self.company_styles = {
            "Google SRE": {
                "focus": ["system_reliability", "error_budgets", "automation"],
                "tone": "collaborative",
                "emphasis": "principles and practices"
            },
            "AWS": {
                "focus": ["well_architected", "managed_services", "cost_optimization"],
                "tone": "practical", 
                "emphasis": "aws services and patterns"
            },
            "Microsoft": {
                "focus": ["azure_platform", "devops", "enterprise_scale"],
                "tone": "structured",
                "emphasis": "enterprise solutions"
            }
        }

    async def process_message(self, session_id: str, user_message: str, 
                            user_id: str, role: str, level: str, 
                            company_style: Optional[str] = None,
                            namespace: str = "global", top_k: int = 6) -> Dict[str, Any]:
        """Process a user message and generate appropriate agent response"""
        
        # Get or create session
        session = self._get_or_create_session(
            session_id, user_id, role, level, company_style, namespace
        )
        
        # Determine current phase and next agent
        current_phase = self._determine_phase(session)
        agent_role = self._select_agent(session, current_phase)
        
        # Retrieve relevant context
        context = await self._retrieve_enhanced_context(
            namespace, user_message, top_k, session, current_phase
        )
        
        # Generate response based on agent role and context
        agent_response = await self._generate_agent_response(
            agent_role, session, user_message, context, current_phase
        )
        
        # Create conversation turn
        turn = ConversationTurn(
            id=str(uuid.uuid4()),
            timestamp=datetime.now(timezone.utc),
            user_message=user_message,
            agent_response=agent_response["question"],
            agent_role=agent_role,
            phase=current_phase,
            confidence_score=agent_response.get("confidence", 0.8),
            context_used=context,
            follow_up_questions=agent_response.get("follow_ups", []),
            hints=agent_response.get("hints", [])
        )
        
        # Update session
        session.turns.append(turn)
        session.current_phase = current_phase
        session.updated_at = datetime.now(timezone.utc)
        
        # Update session state
        self._update_session_state(session, turn)
        
        # Store session
        self.session_store[session_id] = session
        
        return {
            "question": agent_response["question"],
            "rationale": agent_response["rationale"],
            "phase": current_phase.value,
            "agent_role": agent_role.value,
            "session_id": session_id,
            "turn_id": turn.id,
            "used_context": context,
            "follow_up_questions": turn.follow_up_questions,
            "hints": turn.hints,
            "progress": self._calculate_progress(session)
        }
    
    def _get_or_create_session(self, session_id: str, user_id: str, role: str, 
                              level: str, company_style: Optional[str],
                              namespace: str) -> InterviewSession:
        """Get existing session or create new one"""
        if session_id in self.session_store:
            return self.session_store[session_id]
        
        return InterviewSession(
            id=session_id,
            user_id=user_id,
            role=role,
            level=level,
            company_style=company_style,
            namespace=namespace,
            current_phase=InterviewPhase.INTRODUCTION,
            turns=[],
            session_state={
                "topics_covered": [],
                "difficulty_adjustments": 0,
                "performance_indicators": {
                    "technical": 0.0,
                    "communication": 0.0,
                    "problem_solving": 0.0
                }
            },
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
    
    def _determine_phase(self, session: InterviewSession) -> InterviewPhase:
        """Determine the current interview phase based on session state"""
        if not session.turns:
            return InterviewPhase.INTRODUCTION
        
        phase_counts = {}
        for turn in session.turns:
            phase_counts[turn.phase] = phase_counts.get(turn.phase, 0) + 1
        
        current_phase = session.current_phase
        phase_config = self.phase_config[current_phase]
        current_count = phase_counts.get(current_phase, 0)
        
        # Check if we should move to next phase
        if current_count >= phase_config["max_questions"]:
            phase_order = list(InterviewPhase)
            current_idx = phase_order.index(current_phase)
            if current_idx < len(phase_order) - 1:
                return phase_order[current_idx + 1]
        
        return current_phase
    
    def _select_agent(self, session: InterviewSession, phase: InterviewPhase) -> AgentRole:
        """Select appropriate agent based on phase and context"""
        
        # Recent performance indicators
        if session.turns:
            recent_performance = self._analyze_recent_performance(session)
            
            # If candidate is struggling, bring in mentor coach
            if recent_performance["needs_help"]:
                return AgentRole.MENTOR_COACH
            
            # For technical phases, use technical judge for assessment
            if phase in [InterviewPhase.TECHNICAL_BASICS, InterviewPhase.SYSTEM_DESIGN]:
                if len([t for t in session.turns[-3:] if t.agent_role == AgentRole.TECHNICAL_JUDGE]) == 0:
                    return AgentRole.TECHNICAL_JUDGE
        
        # Company specialist for company-specific questions
        if session.company_style and phase != InterviewPhase.INTRODUCTION:
            return AgentRole.COMPANY_SPECIALIST
        
        # Default interviewer
        return AgentRole.INTERVIEWER
    
    async def _retrieve_enhanced_context(self, namespace: str, query: str, 
                                       top_k: int, session: InterviewSession,
                                       phase: InterviewPhase) -> List[Dict[str, Any]]:
        """Enhanced context retrieval with session awareness"""
        
        # Build enhanced query with session context
        enhanced_query = self._build_enhanced_query(query, session, phase)
        
        # Retrieve base context
        context = self.retrieve_ctx(namespace, enhanced_query, top_k)
        
        # Add phase-specific context
        phase_context = await self._get_phase_specific_context(phase, session.role, top_k // 2)
        
        # Add company-specific context if available
        company_context = []
        if session.company_style:
            company_context = await self._get_company_context(
                session.company_style, session.role, top_k // 3
            )
        
        # Combine and deduplicate contexts
        all_context = context + phase_context + company_context
        return self._deduplicate_context(all_context)[:top_k]
    
    def _build_enhanced_query(self, query: str, session: InterviewSession, 
                            phase: InterviewPhase) -> str:
        """Build enhanced query with session context"""
        
        # Add phase context to query
        phase_terms = {
            InterviewPhase.TECHNICAL_BASICS: "fundamentals concepts basics",
            InterviewPhase.SYSTEM_DESIGN: "architecture scalability design patterns",
            InterviewPhase.INCIDENT_RESPONSE: "troubleshooting incident response debugging",
            InterviewPhase.BEHAVIORAL: "leadership communication teamwork",
        }
        
        enhanced_query = query
        if phase in phase_terms:
            enhanced_query += f" {phase_terms[phase]}"
        
        # Add covered topics to avoid repetition
        covered_topics = session.session_state.get("topics_covered", [])
        if covered_topics:
            # This could be used to bias away from already covered topics
            pass
        
        return enhanced_query
    
    async def _generate_agent_response(self, agent_role: AgentRole, 
                                     session: InterviewSession,
                                     user_message: str, context: List[Dict[str, Any]],
                                     phase: InterviewPhase) -> Dict[str, Any]:
        """Generate response based on specific agent role"""
        
        context_text = "\n".join([f"- {c.get('text', '')}" for c in context])
        
        # Build agent-specific system prompt
        system_prompt = self._build_system_prompt(agent_role, session, phase)
        
        # Build user prompt with context and conversation history
        user_prompt = self._build_user_prompt(
            user_message, context_text, session, phase
        )
        
        # Generate response
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        response = self.bedrock_chat(messages)
        
        # Parse structured response
        return self._parse_agent_response(response, agent_role)
    
    def _build_system_prompt(self, agent_role: AgentRole, 
                           session: InterviewSession, phase: InterviewPhase) -> str:
        """Build system prompt based on agent role"""
        
        base_context = f"""You are conducting a {session.role} interview at {session.level} level.
Current phase: {phase.value}. Total turns so far: {len(session.turns)}."""
        
        if session.company_style:
            company_info = self.company_styles.get(session.company_style, {})
            base_context += f"\nCompany style: {session.company_style}"
            base_context += f"\nFocus areas: {company_info.get('focus', [])}"
            base_context += f"\nInterview tone: {company_info.get('tone', 'professional')}"
        
        role_prompts = {
            AgentRole.INTERVIEWER: f"""{base_context}
As the primary interviewer, ask one focused, relevant question that builds on the conversation.
Focus on assessing technical competency and problem-solving approach.
Be conversational but probing.""",
            
            AgentRole.TECHNICAL_JUDGE: f"""{base_context}
As a technical judge, evaluate the candidate's technical response and ask a follow-up question
that tests deeper understanding. Focus on accuracy, completeness, and practical application.""",
            
            AgentRole.MENTOR_COACH: f"""{base_context}
As a supportive mentor, provide guidance while still assessing the candidate.
If they're struggling, offer hints or alternative approaches. Be encouraging but thorough.""",
            
            AgentRole.COMPANY_SPECIALIST: f"""{base_context}
As a {session.company_style} specialist, ask questions specific to how this company 
approaches SRE practices. Focus on company-specific tools, methodologies, and culture."""
        }
        
        return role_prompts.get(agent_role, role_prompts[AgentRole.INTERVIEWER])
    
    def _build_user_prompt(self, user_message: str, context_text: str,
                          session: InterviewSession, phase: InterviewPhase) -> str:
        """Build user prompt with full context"""
        
        # Recent conversation history (last 3 turns)
        recent_history = ""
        if session.turns:
            recent_turns = session.turns[-3:]
            history_lines = []
            for turn in recent_turns:
                history_lines.append(f"Interviewer: {turn.agent_response}")
                if turn != recent_turns[-1]:  # Don't add the user message for the last turn
                    history_lines.append(f"Candidate: {turn.user_message}")
            recent_history = "\n".join(history_lines)
        
        prompt = f"""Context for this question:
{context_text}

Recent conversation:
{recent_history}

Candidate's latest response: {user_message}

Generate your response as JSON with this structure:
{{
    "question": "Your next question",
    "rationale": "Why you're asking this question",
    "confidence": 0.85,
    "follow_ups": ["potential follow-up question 1", "potential follow-up question 2"],
    "hints": ["hint if candidate struggles"]
}}

Focus on the current phase ({phase.value}) and build naturally on the conversation."""
        
        return prompt
    
    def _parse_agent_response(self, response: str, agent_role: AgentRole) -> Dict[str, Any]:
        """Parse agent response, handling both JSON and plain text"""
        try:
            # Try to parse as JSON first
            parsed = json.loads(response)
            return parsed
        except json.JSONDecodeError:
            # Fallback to plain text parsing
            lines = response.split('\n')
            question = lines[0] if lines else response
            
            return {
                "question": question,
                "rationale": f"Generated by {agent_role.value}",
                "confidence": 0.7,
                "follow_ups": [],
                "hints": []
            }
    
    def _analyze_recent_performance(self, session: InterviewSession) -> Dict[str, Any]:
        """Analyze recent performance to guide agent selection"""
        if len(session.turns) < 2:
            return {"needs_help": False, "performance": "unknown"}
        
        recent_turns = session.turns[-3:]
        
        # Simple heuristic: if responses are getting shorter, candidate might need help
        response_lengths = [len(turn.user_message.split()) for turn in recent_turns]
        
        if len(response_lengths) > 1:
            trend = response_lengths[-1] - response_lengths[0]
            needs_help = trend < -5  # Significant decrease in response length
        else:
            needs_help = False
        
        return {
            "needs_help": needs_help,
            "response_trend": response_lengths,
            "performance": "declining" if needs_help else "stable"
        }
    
    def _update_session_state(self, session: InterviewSession, turn: ConversationTurn):
        """Update session state based on latest turn"""
        
        # Extract topics from the conversation
        # This is a simplified version - could use NLP for better topic extraction
        topics = self._extract_topics(turn.user_message)
        session.session_state["topics_covered"].extend(topics)
        
        # Update performance indicators (simplified)
        if len(turn.user_message) > 50:  # Detailed response
            session.session_state["performance_indicators"]["communication"] += 0.1
        
        if any(word in turn.user_message.lower() for word in ["system", "design", "architecture"]):
            session.session_state["performance_indicators"]["technical"] += 0.1
    
    def _extract_topics(self, message: str) -> List[str]:
        """Extract topics from user message (simplified)"""
        # This could be enhanced with NLP libraries
        technical_terms = [
            "kubernetes", "docker", "monitoring", "alerting", "sli", "slo", 
            "load balancer", "database", "cache", "microservices", "scaling"
        ]
        
        found_topics = []
        message_lower = message.lower()
        for term in technical_terms:
            if term in message_lower:
                found_topics.append(term)
        
        return found_topics
    
    def _calculate_progress(self, session: InterviewSession) -> Dict[str, Any]:
        """Calculate interview progress"""
        total_phases = len(InterviewPhase)
        current_phase_index = list(InterviewPhase).index(session.current_phase)
        
        progress_percentage = (current_phase_index / total_phases) * 100
        
        return {
            "percentage": min(progress_percentage, 95),  # Cap at 95% until completion
            "phase": session.current_phase.value,
            "phase_index": current_phase_index,
            "total_phases": total_phases,
            "turns_completed": len(session.turns)
        }
    
    async def _get_phase_specific_context(self, phase: InterviewPhase, 
                                        role: str, k: int) -> List[Dict[str, Any]]:
        """Get context specific to interview phase"""
        phase_queries = {
            InterviewPhase.TECHNICAL_BASICS: f"{role} fundamentals monitoring observability",
            InterviewPhase.SYSTEM_DESIGN: f"{role} architecture scalability design patterns",
            InterviewPhase.INCIDENT_RESPONSE: f"{role} incident response troubleshooting",
            InterviewPhase.BEHAVIORAL: f"{role} leadership communication teamwork"
        }
        
        query = phase_queries.get(phase, f"{role} interview questions")
        return self.retrieve_ctx("sre-basics", query, k)
    
    async def _get_company_context(self, company_style: str, role: str, k: int) -> List[Dict[str, Any]]:
        """Get company-specific context"""
        namespace_map = {
            "Google SRE": "google-sre",
            "AWS": "aws-sre", 
            "Microsoft": "microsoft-sre"
        }
        
        namespace = namespace_map.get(company_style, "sre-basics")
        return self.retrieve_ctx(namespace, f"{role} {company_style}", k)
    
    def _deduplicate_context(self, contexts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate context items"""
        seen_texts = set()
        unique_contexts = []
        
        for ctx in contexts:
            text = ctx.get('text', '')
            if text not in seen_texts:
                seen_texts.add(text)
                unique_contexts.append(ctx)
        
        return unique_contexts

    def get_session(self, session_id: str) -> Optional[InterviewSession]:
        """Get session by ID"""
        return self.session_store.get(session_id)
    
    def get_session_summary(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session summary for reporting"""
        session = self.get_session(session_id)
        if not session:
            return None
        
        return {
            "session": session.to_dict(),
            "statistics": {
                "total_turns": len(session.turns),
                "phases_completed": len(set(turn.phase for turn in session.turns)),
                "average_response_length": sum(len(turn.user_message) for turn in session.turns) / len(session.turns) if session.turns else 0,
                "topics_covered": session.session_state.get("topics_covered", []),
                "performance_indicators": session.session_state.get("performance_indicators", {})
            }
        }
