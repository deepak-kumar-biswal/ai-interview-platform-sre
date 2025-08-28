"""Enhanced Assessment System

Advanced assessment module with ML-based scoring, detailed analysis,
and personalized feedback generation for interview candidates.
"""

import asyncio
import json
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import re
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)

class AssessmentDimension(Enum):
    TECHNICAL = "technical"
    COMMUNICATION = "communication"
    PROBLEM_SOLVING = "problem_solving"
    CONFIDENCE = "confidence"
    LEADERSHIP = "leadership"
    SYSTEM_THINKING = "system_thinking"

@dataclass
class AssessmentCriteria:
    """Criteria for assessment scoring"""
    keyword_indicators: List[str]
    complexity_indicators: List[str]
    negative_indicators: List[str]
    weight: float = 1.0

class EnhancedAssessmentEngine:
    """Advanced assessment engine with ML-based scoring"""
    
    def __init__(self, bedrock_client=None):
        self.bedrock_client = bedrock_client
        
        # Define assessment criteria for each dimension
        self.assessment_criteria = {
            AssessmentDimension.TECHNICAL: AssessmentCriteria(
                keyword_indicators=[
                    "kubernetes", "docker", "microservices", "api", "database",
                    "caching", "load balancer", "monitoring", "logging", "metrics",
                    "sli", "slo", "sla", "observability", "alerting", "prometheus",
                    "grafana", "elasticsearch", "redis", "postgresql", "mysql",
                    "aws", "gcp", "azure", "terraform", "ansible", "helm",
                    "ci/cd", "jenkins", "github actions", "automation"
                ],
                complexity_indicators=[
                    "architecture", "scalability", "reliability", "availability",
                    "consistency", "partition tolerance", "cap theorem",
                    "distributed systems", "consensus", "sharding", "replication",
                    "circuit breaker", "bulkhead", "retry", "timeout",
                    "blue-green deployment", "canary deployment", "rollback"
                ],
                negative_indicators=[
                    "i don't know", "not sure", "maybe", "i think", "probably",
                    "i'm not familiar", "never worked with", "not experienced"
                ],
                weight=1.5
            ),
            
            AssessmentDimension.COMMUNICATION: AssessmentCriteria(
                keyword_indicators=[
                    "because", "therefore", "however", "furthermore", "additionally",
                    "for example", "specifically", "in other words", "to clarify",
                    "let me explain", "the reason is", "this means", "as a result"
                ],
                complexity_indicators=[
                    "trade-off", "balance", "consideration", "implication",
                    "consequence", "benefit", "drawback", "advantage", "disadvantage",
                    "perspective", "approach", "strategy", "methodology"
                ],
                negative_indicators=[
                    "um", "uh", "like", "you know", "kind of", "sort of",
                    "i guess", "whatever", "stuff", "things"
                ],
                weight=1.0
            ),
            
            AssessmentDimension.PROBLEM_SOLVING: AssessmentCriteria(
                keyword_indicators=[
                    "first", "then", "next", "finally", "step by step",
                    "approach", "methodology", "solution", "alternative",
                    "option", "consider", "evaluate", "analyze", "investigate",
                    "root cause", "troubleshoot", "debug", "identify", "isolate"
                ],
                complexity_indicators=[
                    "systematic", "methodical", "comprehensive", "holistic",
                    "multi-faceted", "iterative", "incremental", "progressive",
                    "prioritize", "optimize", "refactor", "redesign"
                ],
                negative_indicators=[
                    "random", "guess", "hope", "try everything", "no idea",
                    "impossible", "can't be done", "too difficult"
                ],
                weight=1.3
            ),
            
            AssessmentDimension.CONFIDENCE: AssessmentCriteria(
                keyword_indicators=[
                    "definitely", "certainly", "absolutely", "clearly", "obviously",
                    "without doubt", "confident", "sure", "positive", "certain",
                    "experienced with", "familiar with", "worked with", "implemented"
                ],
                complexity_indicators=[
                    "proven", "validated", "tested", "successful", "effective",
                    "reliable", "stable", "production-ready", "battle-tested"
                ],
                negative_indicators=[
                    "not sure", "maybe", "possibly", "might", "could be",
                    "i think", "probably", "perhaps", "unsure"
                ],
                weight=0.8
            ),
            
            AssessmentDimension.SYSTEM_THINKING: AssessmentCriteria(
                keyword_indicators=[
                    "system", "component", "integration", "interaction", "dependency",
                    "upstream", "downstream", "flow", "pipeline", "workflow",
                    "ecosystem", "environment", "infrastructure", "platform"
                ],
                complexity_indicators=[
                    "end-to-end", "holistic", "comprehensive", "interconnected",
                    "cascading", "ripple effect", "domino effect", "feedback loop",
                    "bottleneck", "single point of failure", "redundancy"
                ],
                negative_indicators=[
                    "isolated", "standalone", "independent", "separate",
                    "doesn't matter", "not related", "unconnected"
                ],
                weight=1.2
            )
        }
        
        # Performance thresholds for different levels
        self.level_thresholds = {
            "junior": {"min_score": 0.4, "target_score": 0.6},
            "mid": {"min_score": 0.5, "target_score": 0.7},
            "senior": {"min_score": 0.6, "target_score": 0.8},
            "staff": {"min_score": 0.7, "target_score": 0.85},
            "principal": {"min_score": 0.75, "target_score": 0.9}
        }

    async def assess_conversation(self, conversation_turns: List[Dict[str, Any]], 
                                session_context: Dict[str, Any]) -> Dict[str, Any]:
        """Comprehensive assessment of entire conversation"""
        
        if not conversation_turns:
            return self._create_empty_assessment()
        
        # Extract user messages for analysis
        user_messages = [turn.get("user_message", "") for turn in conversation_turns]
        combined_text = " ".join(user_messages)
        
        # Calculate dimension scores
        dimension_scores = {}
        detailed_breakdown = {}
        
        for dimension in AssessmentDimension:
            score, breakdown = await self._assess_dimension(
                combined_text, user_messages, dimension, session_context
            )
            dimension_scores[dimension.value] = score
            detailed_breakdown[dimension.value] = breakdown
        
        # Calculate overall score with weighted average
        overall_score = self._calculate_overall_score(dimension_scores)
        
        # Generate insights and recommendations
        insights = await self._generate_insights(
            dimension_scores, detailed_breakdown, session_context
        )
        
        # Create comprehensive assessment
        assessment = {
            "overall_score": overall_score,
            "dimension_scores": dimension_scores,
            "detailed_breakdown": detailed_breakdown,
            "insights": insights,
            "performance_level": self._determine_performance_level(
                overall_score, session_context.get("level", "mid")
            ),
            "recommendations": insights.get("recommendations", []),
            "strengths": insights.get("strengths", []),
            "areas_for_improvement": insights.get("areas_for_improvement", []),
            "next_steps": insights.get("next_steps", []),
            "assessment_metadata": {
                "total_turns": len(conversation_turns),
                "total_words": len(combined_text.split()),
                "assessment_version": "v2.0",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        }
        
        return assessment
    
    async def _assess_dimension(self, combined_text: str, messages: List[str],
                              dimension: AssessmentDimension, 
                              context: Dict[str, Any]) -> Tuple[float, Dict[str, Any]]:
        """Assess a specific dimension with detailed breakdown"""
        
        criteria = self.assessment_criteria[dimension]
        
        # Text-based analysis
        text_score, text_breakdown = self._analyze_text_indicators(
            combined_text, criteria
        )
        
        # Progression analysis (how responses evolved)
        progression_score = self._analyze_response_progression(messages, dimension)
        
        # Context-aware adjustments
        context_adjustment = self._get_context_adjustment(dimension, context)
        
        # ML-based analysis (if available)
        ml_score = 0.0
        if self.bedrock_client:
            ml_score = await self._ml_based_assessment(
                combined_text, dimension, context
            )
        
        # Combine scores
        base_score = (text_score * 0.4 + progression_score * 0.3 + ml_score * 0.3)
        final_score = max(0.0, min(1.0, base_score + context_adjustment))
        
        breakdown = {
            "text_score": text_score,
            "progression_score": progression_score,
            "ml_score": ml_score,
            "context_adjustment": context_adjustment,
            "final_score": final_score,
            "indicators": text_breakdown,
            "analysis_details": {
                "word_count": len(combined_text.split()),
                "response_count": len(messages),
                "avg_response_length": np.mean([len(msg.split()) for msg in messages]) if messages else 0
            }
        }
        
        return final_score, breakdown
    
    def _analyze_text_indicators(self, text: str, criteria: AssessmentCriteria) -> Tuple[float, Dict[str, Any]]:
        """Analyze text for specific indicators"""
        text_lower = text.lower()
        words = text_lower.split()
        total_words = len(words)
        
        if total_words == 0:
            return 0.0, {"reason": "No text to analyze"}
        
        # Count indicators
        keyword_hits = sum(1 for keyword in criteria.keyword_indicators 
                          if keyword.lower() in text_lower)
        complexity_hits = sum(1 for indicator in criteria.complexity_indicators 
                             if indicator.lower() in text_lower)
        negative_hits = sum(1 for indicator in criteria.negative_indicators 
                           if indicator.lower() in text_lower)
        
        # Calculate scores
        keyword_score = min(1.0, keyword_hits / 10.0)  # Normalize to max 10 keywords
        complexity_score = min(1.0, complexity_hits / 5.0)  # Normalize to max 5 complexity terms
        negative_penalty = min(0.5, negative_hits / 5.0)  # Cap penalty at 0.5
        
        # Combine scores
        base_score = (keyword_score * 0.6 + complexity_score * 0.4) - negative_penalty
        final_score = max(0.0, min(1.0, base_score))
        
        breakdown = {
            "keyword_hits": keyword_hits,
            "complexity_hits": complexity_hits,
            "negative_hits": negative_hits,
            "keyword_score": keyword_score,
            "complexity_score": complexity_score,
            "negative_penalty": negative_penalty,
            "word_count": total_words
        }
        
        return final_score, breakdown
    
    def _analyze_response_progression(self, messages: List[str], 
                                    dimension: AssessmentDimension) -> float:
        """Analyze how responses progressed throughout the conversation"""
        
        if len(messages) < 2:
            return 0.5  # Neutral score for insufficient data
        
        # Calculate response lengths and complexity over time
        response_lengths = [len(msg.split()) for msg in messages]
        
        # Look for improvement trends
        if len(response_lengths) >= 3:
            # Calculate trend (simple linear regression slope)
            x = np.array(range(len(response_lengths)))
            y = np.array(response_lengths)
            
            if len(x) > 1 and np.std(x) > 0:
                correlation = np.corrcoef(x, y)[0, 1]
                # Positive correlation indicates improving responses
                trend_score = max(0.0, min(1.0, (correlation + 1) / 2))
            else:
                trend_score = 0.5
        else:
            trend_score = 0.5
        
        # Check for consistency (not too much variation)
        if response_lengths:
            consistency = 1.0 - min(1.0, np.std(response_lengths) / np.mean(response_lengths))
        else:
            consistency = 0.5
        
        # Balance trend and consistency
        progression_score = trend_score * 0.7 + consistency * 0.3
        
        return max(0.0, min(1.0, progression_score))
    
    def _get_context_adjustment(self, dimension: AssessmentDimension, 
                              context: Dict[str, Any]) -> float:
        """Get context-based score adjustments"""
        adjustment = 0.0
        
        # Level-based adjustments
        level = context.get("level", "mid").lower()
        if level == "junior":
            adjustment += 0.1  # Slightly more lenient for juniors
        elif level in ["staff", "principal"]:
            adjustment -= 0.1  # Higher bar for senior levels
        
        # Role-specific adjustments
        role = context.get("role", "").lower()
        if "sre" in role and dimension == AssessmentDimension.SYSTEM_THINKING:
            adjustment += 0.05  # SREs should excel at systems thinking
        
        # Company style adjustments
        company_style = context.get("company_style", "")
        if company_style == "Google SRE" and dimension == AssessmentDimension.TECHNICAL:
            adjustment += 0.05  # Google SRE emphasizes technical depth
        
        return adjustment
    
    async def _ml_based_assessment(self, text: str, dimension: AssessmentDimension,
                                 context: Dict[str, Any]) -> float:
        """Use ML model for advanced assessment"""
        
        if not self.bedrock_client:
            return 0.5  # Neutral score if no ML available
        
        try:
            prompt = f"""Analyze the following interview response for {dimension.value} competency in an SRE context.
            
Role: {context.get('role', 'SRE')}
Level: {context.get('level', 'mid')}
Company Style: {context.get('company_style', 'Generic')}

Response to analyze:
{text}

Provide a score from 0.0 to 1.0 for {dimension.value} competency, considering:
- Technical accuracy and depth
- Clarity of explanation
- Problem-solving approach
- Industry best practices
- Level-appropriate knowledge

Respond with only a number between 0.0 and 1.0."""

            response = self.bedrock_client([{
                "role": "user", 
                "content": prompt
            }])
            
            # Extract score from response
            score_match = re.search(r'(\d*\.?\d+)', response)
            if score_match:
                score = float(score_match.group(1))
                return max(0.0, min(1.0, score))
            else:
                return 0.5
                
        except Exception as e:
            logger.warning(f"ML assessment failed for {dimension.value}: {e}")
            return 0.5
    
    def _calculate_overall_score(self, dimension_scores: Dict[str, float]) -> float:
        """Calculate weighted overall score"""
        
        if not dimension_scores:
            return 0.0
        
        weighted_sum = 0.0
        total_weight = 0.0
        
        for dimension_name, score in dimension_scores.items():
            try:
                dimension = AssessmentDimension(dimension_name)
                weight = self.assessment_criteria[dimension].weight
                weighted_sum += score * weight
                total_weight += weight
            except (ValueError, KeyError):
                # Handle unknown dimensions
                weighted_sum += score
                total_weight += 1.0
        
        return weighted_sum / total_weight if total_weight > 0 else 0.0
    
    async def _generate_insights(self, dimension_scores: Dict[str, float],
                               detailed_breakdown: Dict[str, Any],
                               context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive insights and recommendations"""
        
        # Identify strengths and areas for improvement
        sorted_scores = sorted(dimension_scores.items(), key=lambda x: x[1], reverse=True)
        
        strengths = []
        areas_for_improvement = []
        
        for dimension_name, score in sorted_scores:
            if score >= 0.7:
                strengths.append(self._get_strength_description(dimension_name, score))
            elif score < 0.5:
                areas_for_improvement.append(
                    self._get_improvement_description(dimension_name, score)
                )
        
        # Generate specific recommendations
        recommendations = self._generate_recommendations(
            dimension_scores, context
        )
        
        # Generate next steps
        next_steps = self._generate_next_steps(
            dimension_scores, context
        )
        
        # Create narrative summary
        summary = self._generate_summary(
            dimension_scores, context, strengths, areas_for_improvement
        )
        
        return {
            "strengths": strengths,
            "areas_for_improvement": areas_for_improvement,
            "recommendations": recommendations,
            "next_steps": next_steps,
            "summary": summary
        }
    
    def _get_strength_description(self, dimension: str, score: float) -> str:
        """Get description for strength areas"""
        descriptions = {
            "technical": f"Strong technical knowledge and familiarity with SRE tools and practices (Score: {score:.2f})",
            "communication": f"Clear and articulate communication with good use of technical terminology (Score: {score:.2f})",
            "problem_solving": f"Systematic and methodical approach to problem-solving (Score: {score:.2f})",
            "confidence": f"Confident responses demonstrating good domain knowledge (Score: {score:.2f})",
            "system_thinking": f"Excellent understanding of system interactions and dependencies (Score: {score:.2f})"
        }
        return descriptions.get(dimension, f"Strong performance in {dimension} (Score: {score:.2f})")
    
    def _get_improvement_description(self, dimension: str, score: float) -> str:
        """Get description for improvement areas"""
        descriptions = {
            "technical": f"Technical knowledge could be deeper, focus on core SRE practices and tools (Score: {score:.2f})",
            "communication": f"Communication could be clearer and more structured (Score: {score:.2f})",
            "problem_solving": f"Problem-solving approach could be more systematic and methodical (Score: {score:.2f})",
            "confidence": f"Responses show uncertainty, build confidence through more practice (Score: {score:.2f})",
            "system_thinking": f"Consider system-wide implications and interdependencies more thoroughly (Score: {score:.2f})"
        }
        return descriptions.get(dimension, f"Room for improvement in {dimension} (Score: {score:.2f})")
    
    def _generate_recommendations(self, dimension_scores: Dict[str, float],
                                context: Dict[str, Any]) -> List[str]:
        """Generate specific recommendations"""
        recommendations = []
        
        level = context.get("level", "mid")
        role = context.get("role", "SRE")
        
        # Technical recommendations
        if dimension_scores.get("technical", 0) < 0.6:
            recommendations.extend([
                f"Deepen knowledge of {role} fundamentals including monitoring, alerting, and observability",
                "Practice with hands-on labs for cloud platforms (AWS, GCP, Azure)",
                "Study system design patterns and distributed systems concepts"
            ])
        
        # Communication recommendations
        if dimension_scores.get("communication", 0) < 0.6:
            recommendations.extend([
                "Practice explaining technical concepts clearly and concisely",
                "Use the STAR method (Situation, Task, Action, Result) for behavioral questions",
                "Work on structuring responses with clear logic flow"
            ])
        
        # Problem-solving recommendations
        if dimension_scores.get("problem_solving", 0) < 0.6:
            recommendations.extend([
                "Develop a systematic troubleshooting methodology",
                "Practice root cause analysis techniques",
                "Study incident response frameworks and runbooks"
            ])
        
        return recommendations
    
    def _generate_next_steps(self, dimension_scores: Dict[str, float],
                           context: Dict[str, Any]) -> List[str]:
        """Generate actionable next steps"""
        next_steps = []
        
        # Identify the weakest area
        if dimension_scores:
            weakest_dimension = min(dimension_scores.items(), key=lambda x: x[1])
            dimension_name, score = weakest_dimension
            
            if score < 0.5:
                next_steps.extend([
                    f"Focus immediate attention on improving {dimension_name.replace('_', ' ')}",
                    "Schedule practice sessions to address identified gaps",
                    "Seek mentoring or additional training in weak areas"
                ])
        
        # General next steps based on overall performance
        overall_score = sum(dimension_scores.values()) / len(dimension_scores) if dimension_scores else 0
        
        if overall_score < 0.6:
            next_steps.extend([
                "Consider additional preparation before the next interview",
                "Practice with mock interviews focusing on identified areas",
                "Review fundamental concepts and best practices"
            ])
        elif overall_score >= 0.8:
            next_steps.extend([
                "Continue to the next round with confidence",
                "Prepare for more advanced technical discussions",
                "Focus on leadership and strategic thinking questions"
            ])
        
        return next_steps
    
    def _generate_summary(self, dimension_scores: Dict[str, float],
                         context: Dict[str, Any], strengths: List[str],
                         areas_for_improvement: List[str]) -> str:
        """Generate narrative summary"""
        
        overall_score = sum(dimension_scores.values()) / len(dimension_scores) if dimension_scores else 0
        level = context.get("level", "mid")
        role = context.get("role", "SRE")
        
        performance_level = "excellent" if overall_score >= 0.8 else \
                          "good" if overall_score >= 0.6 else \
                          "fair" if overall_score >= 0.4 else "needs improvement"
        
        summary = f"The candidate demonstrated {performance_level} performance for a {level} {role} position "
        summary += f"with an overall score of {overall_score:.2f}. "
        
        if strengths:
            summary += "Key strengths include strong performance in "
            summary += ", ".join([s.split("(Score:")[0].strip().lower() for s in strengths[:2]])
            summary += ". "
        
        if areas_for_improvement:
            summary += "Areas for development include "
            summary += ", ".join([a.split("(Score:")[0].strip().lower() for a in areas_for_improvement[:2]])
            summary += ". "
        
        if overall_score >= 0.7:
            summary += "The candidate shows strong potential and readiness for the role."
        elif overall_score >= 0.5:
            summary += "With focused improvement in identified areas, the candidate could be successful in this role."
        else:
            summary += "Additional preparation and development would be beneficial before proceeding."
        
        return summary
    
    def _determine_performance_level(self, overall_score: float, target_level: str) -> str:
        """Determine performance level relative to target"""
        
        thresholds = self.level_thresholds.get(target_level.lower(), 
                                             self.level_thresholds["mid"])
        
        if overall_score >= thresholds["target_score"]:
            return "exceeds_expectations"
        elif overall_score >= thresholds["min_score"]:
            return "meets_expectations"
        else:
            return "below_expectations"
    
    def _create_empty_assessment(self) -> Dict[str, Any]:
        """Create empty assessment for edge cases"""
        return {
            "overall_score": 0.0,
            "dimension_scores": {dim.value: 0.0 for dim in AssessmentDimension},
            "detailed_breakdown": {},
            "insights": {
                "strengths": [],
                "areas_for_improvement": ["No conversation data available for assessment"],
                "recommendations": ["Complete the interview to receive assessment"],
                "next_steps": ["Participate in the interview conversation"],
                "summary": "Assessment unavailable - no interview data to analyze"
            },
            "performance_level": "insufficient_data",
            "recommendations": [],
            "strengths": [],
            "areas_for_improvement": [],
            "next_steps": [],
            "assessment_metadata": {
                "total_turns": 0,
                "total_words": 0,
                "assessment_version": "v2.0",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        }
