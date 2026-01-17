"""
AIStrategyNarrative Schema

AI-generated narrative that explains the deterministic recommendation.
This is SEPARATE from the deterministic output and NEVER modifies it.

HARD CONSTRAINTS:
- AI narrative is explanation-only
- AI cannot modify scores, flags, actions, or any deterministic fields
- AI output is validated against schema and blocklist
- If validation fails, fall back to deterministic-only output
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class EvidenceReference(BaseModel):
    """Reference to a specific deterministic field with its value."""

    field_name: str = Field(
        ...,
        description="Name of the deterministic field being referenced"
    )
    field_value: str = Field(
        ...,
        description="Value of the field at evaluation time"
    )
    interpretation: str = Field(
        ...,
        description="What this value means in context"
    )


class Tradeoff(BaseModel):
    """A tradeoff to consider when implementing recommendations."""

    action: str = Field(..., description="The action being considered")
    benefit: str = Field(..., description="Expected benefit")
    cost: str = Field(..., description="Potential cost or downside")
    context: str = Field(..., description="When this tradeoff matters most")


class SafeExperiment(BaseModel):
    """A low-risk experiment to gather more information."""

    hypothesis: str = Field(..., description="What we want to learn")
    method: str = Field(..., description="How to test it safely")
    success_criteria: str = Field(..., description="How to know if it worked")
    rollback_plan: str = Field(..., description="How to undo if needed")


class AIStrategyNarrative(BaseModel):
    """
    AI-generated narrative explaining the deterministic recommendation.

    This object is:
    - Generated AFTER deterministic evaluation completes
    - SEPARATE from StrategyRecommendation (never modifies it)
    - OPTIONAL (behind a feature flag, off by default)
    - VALIDATED against schema and blocklist before use

    If validation fails, this object is discarded and the system
    continues with deterministic-only output.
    """

    # Metadata
    generated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="When this narrative was generated"
    )
    model_id: str = Field(
        ...,
        description="AI model identifier used for generation"
    )
    generation_latency_ms: float = Field(
        ...,
        ge=0,
        description="Time taken to generate narrative in milliseconds"
    )

    # Core narrative fields
    executive_summary: str = Field(
        ...,
        min_length=50,
        max_length=500,
        description="2-3 sentence summary for executives"
    )

    what_this_means: str = Field(
        ...,
        min_length=100,
        max_length=1000,
        description="Plain-language explanation of the evaluation results"
    )

    evidence_trace: list[EvidenceReference] = Field(
        ...,
        min_length=1,
        max_length=10,
        description="References to deterministic fields that support the narrative"
    )

    tradeoffs: list[Tradeoff] = Field(
        default_factory=list,
        max_length=5,
        description="Key tradeoffs to consider"
    )

    risks: list[str] = Field(
        default_factory=list,
        max_length=5,
        description="Risks to be aware of"
    )

    recommended_questions: list[str] = Field(
        default_factory=list,
        max_length=5,
        description="Questions the team should discuss"
    )

    safe_experiments: list[SafeExperiment] = Field(
        default_factory=list,
        max_length=3,
        description="Low-risk experiments to gather more data"
    )

    uncertainties: list[str] = Field(
        default_factory=list,
        max_length=5,
        description="Claims or assumptions that are not fully grounded in data"
    )

    disclaimer: str = Field(
        default=(
            "This AI-generated narrative is for explanation purposes only. "
            "It does not modify the deterministic evaluation results. "
            "All recommendations require human review and approval."
        ),
        description="Required disclaimer about AI limitations"
    )

    # Validation tracking
    validation_passed: bool = Field(
        default=True,
        description="Whether this narrative passed all validations"
    )
    validation_warnings: list[str] = Field(
        default_factory=list,
        description="Any warnings from validation (non-fatal)"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "model_id": "gpt-4-turbo",
                "generation_latency_ms": 1250.5,
                "executive_summary": (
                    "This casual game shows healthy monetization fundamentals with a "
                    "72.5 health score. One anti-pattern (whale dependency at 45%) "
                    "warrants attention but is not critical."
                ),
                "what_this_means": (
                    "Your game is performing well overall. The retention metrics are "
                    "above industry benchmarks for casual games, and your trust indicators "
                    "are within acceptable ranges for a balanced monetization posture. "
                    "However, 45% of revenue coming from top spenders is approaching "
                    "the threshold where it could become a business risk."
                ),
                "evidence_trace": [
                    {
                        "field_name": "health_score",
                        "field_value": "72.5",
                        "interpretation": "Above 70 indicates healthy strategy"
                    }
                ],
                "tradeoffs": [],
                "risks": ["Revenue concentration in whale segment"],
                "recommended_questions": [
                    "What would happen to revenue if top 10 spenders churned?"
                ],
                "safe_experiments": [],
                "uncertainties": [
                    "Cannot determine if whale spending is organic or driven by promotions"
                ],
                "disclaimer": "This AI-generated narrative is for explanation purposes only."
            }
        }
    }


class AIAuditInfo(BaseModel):
    """Audit information for AI narrative generation."""

    enabled: bool = Field(..., description="Whether AI was enabled for this evaluation")
    attempted: bool = Field(
        default=False,
        description="Whether AI generation was attempted"
    )
    succeeded: bool = Field(
        default=False,
        description="Whether AI generation succeeded"
    )
    model_id: Optional[str] = Field(
        default=None,
        description="Model ID used (if attempted)"
    )
    latency_ms: Optional[float] = Field(
        default=None,
        description="Generation latency in ms (if attempted)"
    )
    input_hash: Optional[str] = Field(
        default=None,
        description="Hash of input sent to AI (for reproducibility)"
    )
    output_hash: Optional[str] = Field(
        default=None,
        description="Hash of AI output (for integrity)"
    )
    validation_passed: Optional[bool] = Field(
        default=None,
        description="Whether output passed validation"
    )
    failure_reason: Optional[str] = Field(
        default=None,
        description="Reason for failure (if failed)"
    )
    blocklist_violations: list[str] = Field(
        default_factory=list,
        description="Any blocklist phrases detected"
    )
