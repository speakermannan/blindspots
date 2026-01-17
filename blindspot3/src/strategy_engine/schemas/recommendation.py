"""
StrategyRecommendation Schema

Output schema representing the strategy evaluation result.
This is a read-only recommendation - it does NOT execute or write back.
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class RiskLevel(str, Enum):
    """Risk level classification."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Severity(str, Enum):
    """Anti-pattern severity."""
    INFO = "info"
    WARNING = "warning"
    SEVERE = "severe"
    CRITICAL = "critical"


class Priority(str, Enum):
    """Recommendation priority."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class AIStatus(str, Enum):
    """AI narrative generation status.

    Provides unambiguous status reporting for CTO-grade auditability.
    When AI is requested, ai_status must never be null.
    """
    DISABLED = "disabled"           # AI was not requested
    REQUESTED = "requested"         # AI was requested but not yet processed
    GENERATED = "generated"         # AI narrative was successfully generated
    FAILED_VALIDATION = "failed_validation"  # AI output failed schema or blocklist validation
    FAILED_GROUNDING = "failed_grounding"    # AI output failed grounding validation
    ERROR = "error"                 # AI generation encountered an error


class CurrentPosture(BaseModel):
    """Current strategy posture evaluation."""

    health_score: float = Field(
        ..., ge=0, le=100,
        description="Overall strategy health score (0-100)"
    )
    risk_level: RiskLevel = Field(..., description="Current risk level")
    lifecycle_fit: float = Field(
        ..., ge=0, le=100,
        description="How well current metrics fit the declared lifecycle stage (0-100)"
    )
    trust_alignment: float = Field(
        ..., ge=0, le=100,
        description="Alignment between declared trust posture and actual behavior (0-100)"
    )

    # Component scores for transparency
    retention_score: float = Field(..., ge=0, le=25, description="Retention health component (0-25)")
    monetization_score: float = Field(..., ge=0, le=25, description="Monetization balance component (0-25)")
    trust_score: float = Field(..., ge=0, le=25, description="Trust health component (0-25)")
    economy_score: float = Field(..., ge=0, le=25, description="Economy health component (0-25)")


class DetectedAntipattern(BaseModel):
    """A detected anti-pattern in the monetization strategy."""

    pattern_id: str = Field(..., description="Unique identifier for the anti-pattern type")
    pattern_name: str = Field(..., description="Human-readable name")
    severity: Severity = Field(..., description="Severity level")
    evidence: dict = Field(..., description="Evidence that triggered detection")
    threshold_breached: str = Field(..., description="Description of which threshold was breached")
    description: str = Field(..., description="Explanation of why this is problematic")


class Recommendation(BaseModel):
    """A bounded strategic recommendation."""

    action_id: str = Field(..., description="Unique identifier for this action type")
    priority: Priority = Field(..., description="Action priority")
    action: str = Field(..., description="Recommended action (what to do)")
    rationale: str = Field(..., description="Why this action is recommended")
    expected_impact: str = Field(..., description="Expected outcome if implemented")
    risk_if_ignored: str = Field(..., description="Risk of not taking this action")

    # Governance fields
    requires_approval: bool = Field(
        default=True,
        description="Whether this action requires human approval before implementation"
    )
    suggested_timeline: str = Field(
        default="review_within_7_days",
        description="Suggested timeline for review"
    )


class Confidence(BaseModel):
    """Confidence assessment for the recommendation.

    Two-part confidence model:
    - data_completeness: based on fields present
    - decision_confidence: trust in conclusions given lifecycle/signal maturity
    """

    score: float = Field(
        ..., ge=0, le=100,
        description="Overall confidence score (equals decision_confidence)"
    )
    calibration_note: str = Field(
        ...,
        description="Note about confidence calibration and limitations"
    )
    data_completeness: float = Field(
        ..., ge=0, le=100,
        description="Percentage of expected data fields that were provided"
    )
    rule_coverage: float = Field(
        ..., ge=0, le=100,
        description="Percentage of applicable rules that could be evaluated"
    )
    decision_confidence: float = Field(
        ..., ge=0, le=100,
        description="Trust in conclusions given lifecycle stage and signal maturity"
    )
    lifecycle_cap_applied: str = Field(
        ...,
        description="Lifecycle-based cap that was applied to decision_confidence"
    )


class ExplanationStep(BaseModel):
    """A step in the explanation trace."""

    step_number: int = Field(..., ge=1)
    component: str = Field(..., description="Which component performed this step")
    operation: str = Field(..., description="What operation was performed")
    inputs: dict = Field(..., description="Input values used")
    output: dict = Field(..., description="Output produced")
    rule_applied: Optional[str] = Field(default=None, description="Rule ID if applicable")


class StrategyRecommendation(BaseModel):
    """
    Complete strategy recommendation output.

    This is the primary output of the Strategy Engine. It contains:
    - Current posture assessment
    - Detected anti-patterns
    - Bounded recommendations
    - Confidence metrics
    - Full explanation trace for auditability

    IMPORTANT: This object is read-only. It does NOT execute any changes.
    All recommendations require human review and approval.
    """

    # Identification
    evaluation_id: str = Field(..., description="Unique evaluation identifier")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    ruleset_version: str = Field(..., description="Version of ruleset used")

    # Input reference
    game_id: str = Field(..., description="Game that was evaluated")
    snapshot_id: Optional[str] = Field(default=None, description="Snapshot that was evaluated")

    # Evaluation results
    current_posture: CurrentPosture = Field(..., description="Current posture assessment")
    detected_antipatterns: list[DetectedAntipattern] = Field(
        default_factory=list,
        description="List of detected anti-patterns"
    )
    recommendations: list[Recommendation] = Field(
        default_factory=list,
        max_length=5,
        description="Bounded list of recommendations (max 5)"
    )

    # Confidence
    confidence: Confidence = Field(..., description="Confidence assessment")

    # Auditability
    explanation_trace: list[ExplanationStep] = Field(
        default_factory=list,
        description="Step-by-step trace of evaluation logic"
    )

    # AI Layer Status (CTO-grade explicit reporting)
    ai_status: AIStatus = Field(
        default=AIStatus.DISABLED,
        description="Explicit AI generation status. Never null when AI is requested."
    )

    # Optional AI layer (flag-gated, does not affect deterministic output)
    # Legacy fields (kept for backward compatibility)
    ai_narrative: Optional[str] = Field(
        default=None,
        description="Optional AI-generated summary (does not affect recommendations)"
    )
    ai_questions: Optional[list[str]] = Field(
        default=None,
        description="Optional AI-generated follow-up questions"
    )

    # New structured AI narrative (Phase 2)
    # Import here to avoid circular dependency
    ai_strategy_narrative: Optional[dict] = Field(
        default=None,
        description="Full AIStrategyNarrative object (serialized). Does not affect deterministic output."
    )
    ai_audit_info: Optional[dict] = Field(
        default=None,
        description="AI generation audit information. Populated whenever ai_status != disabled."
    )

    # Governance
    shadow_mode: bool = Field(
        default=False,
        description="Whether this was generated in shadow mode (simulation only)"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "evaluation_id": "eval-abc123",
                "ruleset_version": "1.0.0",
                "game_id": "puzzle-quest-123",
                "current_posture": {
                    "health_score": 72.5,
                    "risk_level": "medium",
                    "lifecycle_fit": 85.0,
                    "trust_alignment": 70.0,
                    "retention_score": 18.0,
                    "monetization_score": 20.0,
                    "trust_score": 17.5,
                    "economy_score": 17.0
                },
                "detected_antipatterns": [],
                "recommendations": [],
                "confidence": {
                    "score": 85.0,
                    "calibration_note": "High confidence based on complete data",
                    "data_completeness": 100.0,
                    "rule_coverage": 100.0
                }
            }
        }
    }
