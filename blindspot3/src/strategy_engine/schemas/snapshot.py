"""
StrategySnapshot Schema

Input schema representing a point-in-time snapshot of a game's monetization state.
This is the primary input to the Strategy Engine.
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class GameArchetype(str, Enum):
    """Game monetization archetype classification."""
    HYPERCASUAL = "hypercasual"
    CASUAL = "casual"
    MIDCORE = "midcore"
    HARDCORE = "hardcore"


class LifecycleStage(str, Enum):
    """Game lifecycle stage."""
    SOFT_LAUNCH = "soft_launch"
    GROWTH = "growth"
    MATURITY = "maturity"
    DECLINE = "decline"


class TrustPosture(str, Enum):
    """Monetization trust posture - how aggressively the game monetizes."""
    CONSERVATIVE = "conservative"
    BALANCED = "balanced"
    AGGRESSIVE = "aggressive"


class RetentionMetrics(BaseModel):
    """Player retention metrics."""
    d1: float = Field(..., ge=0, le=100, description="Day 1 retention percentage")
    d7: float = Field(..., ge=0, le=100, description="Day 7 retention percentage")
    d30: float = Field(..., ge=0, le=100, description="Day 30 retention percentage")


class StrategySnapshot(BaseModel):
    """
    Point-in-time snapshot of a game's monetization state.

    This schema captures all metrics needed for deterministic strategy evaluation.
    It does NOT include player-level data (that's Blind Spot 1) or
    aggregated analytics (that's Blind Spot 2).
    """

    # Identification
    game_id: str = Field(..., min_length=1, description="Unique game identifier")
    snapshot_id: Optional[str] = Field(default=None, description="Unique snapshot identifier")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Snapshot timestamp")

    # Strategy Context
    archetype: GameArchetype = Field(..., description="Game monetization archetype")
    lifecycle_stage: LifecycleStage = Field(..., description="Current lifecycle stage")
    trust_posture: TrustPosture = Field(..., description="Declared trust posture")

    # Revenue Metrics
    arpdau: float = Field(..., ge=0, description="Average Revenue Per Daily Active User (USD)")
    payer_conversion_rate: float = Field(
        ..., ge=0, le=100,
        description="Percentage of players who have made a purchase"
    )
    whale_share_pct: float = Field(
        ..., ge=0, le=100,
        description="Percentage of revenue from top 1% spenders"
    )

    # Retention
    retention: RetentionMetrics = Field(..., description="Retention metrics")

    # Trust Indicators
    refund_rate: float = Field(
        ..., ge=0, le=100,
        description="Percentage of transactions refunded"
    )
    complaint_rate: float = Field(
        ..., ge=0, le=100,
        description="Percentage of players filing complaints"
    )

    # Engagement & Friction
    offer_frequency_daily: float = Field(
        ..., ge=0,
        description="Average number of monetization offers shown per day per user"
    )
    friction_score: float = Field(
        ..., ge=0, le=10,
        description="Monetization friction score (0=frictionless, 10=maximum friction)"
    )
    avg_session_length_min: float = Field(
        ..., ge=0,
        description="Average session length in minutes"
    )

    # Economy Health
    economy_inflation_index: float = Field(
        ..., ge=0,
        description="Economy inflation index (1.0 = stable, >1.0 = inflating)"
    )

    # Optional metadata
    notes: Optional[str] = Field(default=None, description="Optional notes about this snapshot")

    @field_validator("retention")
    @classmethod
    def validate_retention_order(cls, v: RetentionMetrics) -> RetentionMetrics:
        """Validate that retention decreases over time (D1 >= D7 >= D30)."""
        if v.d1 < v.d7:
            raise ValueError("D1 retention cannot be less than D7 retention")
        if v.d7 < v.d30:
            raise ValueError("D7 retention cannot be less than D30 retention")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "game_id": "puzzle-quest-123",
                "archetype": "casual",
                "lifecycle_stage": "maturity",
                "trust_posture": "balanced",
                "arpdau": 0.15,
                "payer_conversion_rate": 3.5,
                "whale_share_pct": 45.0,
                "retention": {"d1": 42.0, "d7": 18.0, "d30": 8.0},
                "refund_rate": 1.2,
                "complaint_rate": 0.5,
                "offer_frequency_daily": 4.0,
                "friction_score": 5.5,
                "avg_session_length_min": 12.0,
                "economy_inflation_index": 1.05
            }
        }
    }
