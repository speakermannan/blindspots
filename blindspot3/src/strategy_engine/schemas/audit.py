"""
AuditLog Schema

Defines audit log entries for governance and traceability.
Every evaluation is logged for compliance and review.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class AuditAction(str, Enum):
    """Types of auditable actions."""
    EVALUATION_STARTED = "evaluation_started"
    EVALUATION_COMPLETED = "evaluation_completed"
    EVALUATION_FAILED = "evaluation_failed"
    ANTIPATTERN_DETECTED = "antipattern_detected"
    RECOMMENDATION_GENERATED = "recommendation_generated"
    RULESET_LOADED = "ruleset_loaded"
    SHADOW_MODE_EVALUATION = "shadow_mode_evaluation"
    AI_NARRATIVE_GENERATED = "ai_narrative_generated"
    AI_NARRATIVE_FAILED = "ai_narrative_failed"
    AI_NARRATIVE_VALIDATION_FAILED = "ai_narrative_validation_failed"
    AI_BLOCKLIST_VIOLATION = "ai_blocklist_violation"
    CONFIGURATION_CHANGED = "configuration_changed"


class AuditLogEntry(BaseModel):
    """
    A single audit log entry.

    All strategy engine operations are logged for:
    - Compliance and governance
    - Debugging and traceability
    - Performance monitoring
    - Post-hoc analysis
    """

    # Identification
    log_id: str = Field(..., description="Unique log entry identifier")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    # Context
    evaluation_id: Optional[str] = Field(
        default=None,
        description="Associated evaluation ID if applicable"
    )
    game_id: Optional[str] = Field(
        default=None,
        description="Associated game ID if applicable"
    )

    # Action
    action: AuditAction = Field(..., description="Type of action logged")
    component: str = Field(..., description="Component that performed the action")

    # Details
    details: dict[str, Any] = Field(
        default_factory=dict,
        description="Action-specific details"
    )

    # Inputs/Outputs for reproducibility
    inputs_hash: Optional[str] = Field(
        default=None,
        description="Hash of inputs for reproducibility verification"
    )
    outputs_hash: Optional[str] = Field(
        default=None,
        description="Hash of outputs for integrity verification"
    )

    # Performance
    duration_ms: Optional[float] = Field(
        default=None,
        description="Operation duration in milliseconds"
    )

    # Governance
    ruleset_version: Optional[str] = Field(
        default=None,
        description="Ruleset version in use"
    )
    shadow_mode: bool = Field(
        default=False,
        description="Whether this occurred in shadow mode"
    )

    # Error handling
    error: Optional[str] = Field(
        default=None,
        description="Error message if action failed"
    )
    error_traceback: Optional[str] = Field(
        default=None,
        description="Error traceback if action failed"
    )

    # AI-specific audit fields
    ai_enabled: Optional[bool] = Field(
        default=None,
        description="Whether AI narrative generation was enabled"
    )
    ai_model_id: Optional[str] = Field(
        default=None,
        description="AI model identifier used"
    )
    ai_input_hash: Optional[str] = Field(
        default=None,
        description="Hash of input sent to AI"
    )
    ai_output_hash: Optional[str] = Field(
        default=None,
        description="Hash of AI output"
    )
    ai_latency_ms: Optional[float] = Field(
        default=None,
        description="AI generation latency in milliseconds"
    )
    ai_validation_passed: Optional[bool] = Field(
        default=None,
        description="Whether AI output passed validation"
    )
    ai_blocklist_violations: Optional[list[str]] = Field(
        default=None,
        description="Blocklisted phrases detected in AI output"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "log_id": "log-xyz789",
                "evaluation_id": "eval-abc123",
                "game_id": "puzzle-quest-123",
                "action": "evaluation_completed",
                "component": "StrategyEvaluator",
                "details": {
                    "health_score": 72.5,
                    "antipatterns_found": 1,
                    "recommendations_generated": 2
                },
                "duration_ms": 45.2,
                "ruleset_version": "1.0.0"
            }
        }
    }


class AuditSummary(BaseModel):
    """Summary of audit logs for a time period."""

    period_start: datetime
    period_end: datetime

    total_evaluations: int = Field(default=0)
    successful_evaluations: int = Field(default=0)
    failed_evaluations: int = Field(default=0)
    shadow_mode_evaluations: int = Field(default=0)

    antipatterns_detected: dict[str, int] = Field(
        default_factory=dict,
        description="Count of each anti-pattern type detected"
    )
    recommendations_generated: dict[str, int] = Field(
        default_factory=dict,
        description="Count of each recommendation type generated"
    )

    average_health_score: Optional[float] = Field(default=None)
    average_evaluation_duration_ms: Optional[float] = Field(default=None)

    games_evaluated: list[str] = Field(
        default_factory=list,
        description="List of unique game IDs evaluated"
    )
    ruleset_versions_used: list[str] = Field(
        default_factory=list,
        description="List of ruleset versions used"
    )
