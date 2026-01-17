"""
RuleSet Schema

Defines versioned rule sets for deterministic strategy evaluation.
Rules are explicit, auditable, and never learned automatically.
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class RuleCategory(str, Enum):
    """Categories of rules."""
    RETENTION = "retention"
    MONETIZATION = "monetization"
    TRUST = "trust"
    ECONOMY = "economy"
    ANTIPATTERN = "antipattern"
    LIFECYCLE = "lifecycle"


class ComparisonOperator(str, Enum):
    """Comparison operators for threshold rules."""
    GT = "gt"  # greater than
    GTE = "gte"  # greater than or equal
    LT = "lt"  # less than
    LTE = "lte"  # less than or equal
    EQ = "eq"  # equal
    BETWEEN = "between"  # between two values


class ThresholdConfig(BaseModel):
    """Configuration for a threshold-based rule."""

    metric: str = Field(..., description="Metric path to evaluate (e.g., 'retention.d1')")
    operator: ComparisonOperator = Field(..., description="Comparison operator")
    value: float = Field(..., description="Threshold value")
    value_upper: Optional[float] = Field(
        default=None,
        description="Upper bound for BETWEEN operator"
    )

    # Context-specific thresholds
    archetype_modifiers: Optional[dict[str, float]] = Field(
        default=None,
        description="Multipliers per archetype (e.g., {'hardcore': 0.8})"
    )
    lifecycle_modifiers: Optional[dict[str, float]] = Field(
        default=None,
        description="Multipliers per lifecycle stage"
    )


class RuleDefinition(BaseModel):
    """Definition of a single evaluation rule."""

    rule_id: str = Field(..., description="Unique rule identifier")
    name: str = Field(..., description="Human-readable rule name")
    category: RuleCategory = Field(..., description="Rule category")
    description: str = Field(..., description="What this rule evaluates")

    # Evaluation logic
    thresholds: list[ThresholdConfig] = Field(
        ...,
        description="Threshold configurations for this rule"
    )
    logic: str = Field(
        default="all",
        description="Logic for combining thresholds: 'all' (AND) or 'any' (OR)"
    )

    # Scoring
    max_score: float = Field(
        default=25.0,
        description="Maximum score contribution"
    )
    weight: float = Field(
        default=1.0,
        description="Weight multiplier for this rule"
    )

    # Metadata
    rationale: str = Field(..., description="Why this rule exists")
    references: Optional[list[str]] = Field(
        default=None,
        description="References supporting this rule"
    )

    # Governance
    requires_review_if_changed: bool = Field(
        default=True,
        description="Whether changes to this rule require review"
    )


class AntipatternDefinition(BaseModel):
    """Definition of an anti-pattern detection rule."""

    pattern_id: str = Field(..., description="Unique anti-pattern identifier")
    name: str = Field(..., description="Human-readable name")
    description: str = Field(..., description="What this anti-pattern represents")
    severity_default: str = Field(..., description="Default severity level")

    # Detection conditions (all must be true)
    conditions: list[ThresholdConfig] = Field(
        ...,
        description="Conditions that trigger this anti-pattern"
    )

    # Contextual modifiers
    severity_modifiers: Optional[dict[str, str]] = Field(
        default=None,
        description="Severity modifications based on context"
    )

    # Associated recommendation
    recommended_action_id: str = Field(
        ...,
        description="ID of the recommended action when detected"
    )


class RecommendationTemplate(BaseModel):
    """Template for generating recommendations."""

    action_id: str = Field(..., description="Unique action identifier")
    action_template: str = Field(..., description="Action text template")
    rationale_template: str = Field(..., description="Rationale text template")
    expected_impact_template: str = Field(..., description="Expected impact template")
    risk_if_ignored_template: str = Field(..., description="Risk template")
    default_priority: str = Field(..., description="Default priority level")

    # Context
    applicable_antipatterns: list[str] = Field(
        ...,
        description="Anti-pattern IDs this recommendation addresses"
    )
    applicable_archetypes: Optional[list[str]] = Field(
        default=None,
        description="Archetypes this applies to (None = all)"
    )
    applicable_lifecycle_stages: Optional[list[str]] = Field(
        default=None,
        description="Lifecycle stages this applies to (None = all)"
    )


class RuleSet(BaseModel):
    """
    Complete versioned rule set for strategy evaluation.

    Rule sets are:
    - Explicitly defined (no ML/learning)
    - Versioned for auditability
    - Human-approved before deployment
    """

    version: str = Field(..., description="Semantic version (e.g., '1.0.0')")
    name: str = Field(..., description="Rule set name")
    description: str = Field(..., description="Rule set description")

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    effective_from: datetime = Field(..., description="When this ruleset becomes effective")
    deprecated_at: Optional[datetime] = Field(
        default=None,
        description="When this ruleset was deprecated"
    )

    # Rules
    scoring_rules: list[RuleDefinition] = Field(
        ...,
        description="Rules for health score calculation"
    )
    antipattern_rules: list[AntipatternDefinition] = Field(
        ...,
        description="Anti-pattern detection rules"
    )
    recommendation_templates: list[RecommendationTemplate] = Field(
        ...,
        description="Templates for generating recommendations"
    )

    # Archetype-specific baselines
    archetype_baselines: dict[str, dict[str, float]] = Field(
        ...,
        description="Expected metric baselines per archetype"
    )

    # Governance
    approved_by: Optional[str] = Field(
        default=None,
        description="Who approved this ruleset"
    )
    approval_notes: Optional[str] = Field(
        default=None,
        description="Notes from approval process"
    )
    change_log: list[str] = Field(
        default_factory=list,
        description="List of changes from previous version"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "version": "1.0.0",
                "name": "Default Strategy Rules",
                "description": "Initial rule set for monetization strategy evaluation",
                "effective_from": "2024-01-01T00:00:00Z"
            }
        }
    }
