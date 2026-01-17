"""
Deterministic Health Scoring Engine

Calculates strategy health score using explicit rules and thresholds.
NO machine learning. NO automatic threshold adjustment.
All logic is transparent and auditable.
"""

from dataclasses import dataclass
from typing import Optional

from ..schemas.snapshot import (
    GameArchetype,
    LifecycleStage,
    StrategySnapshot,
    TrustPosture,
)
from ..schemas.recommendation import ExplanationStep


@dataclass
class ScoreComponent:
    """A component of the health score."""
    name: str
    score: float
    max_score: float
    details: dict


class HealthScorer:
    """
    Deterministic health scoring engine.

    Calculates a 0-100 health score based on four components:
    - Retention Health (25 points)
    - Monetization Balance (25 points)
    - Trust Score (25 points)
    - Economy Health (25 points)

    All thresholds are explicit and archetype/lifecycle-aware.
    """

    # Retention thresholds by archetype (D1, D7, D30 - "good" minimums)
    RETENTION_THRESHOLDS = {
        GameArchetype.HYPERCASUAL: {"d1": 35, "d7": 8, "d30": 2},
        GameArchetype.CASUAL: {"d1": 40, "d7": 15, "d30": 5},
        GameArchetype.MIDCORE: {"d1": 45, "d7": 20, "d30": 8},
        GameArchetype.HARDCORE: {"d1": 50, "d7": 25, "d30": 12},
    }

    # ARPDAU expectations by archetype (USD)
    ARPDAU_THRESHOLDS = {
        GameArchetype.HYPERCASUAL: {"min": 0.02, "good": 0.05, "max": 0.15},
        GameArchetype.CASUAL: {"min": 0.05, "good": 0.12, "max": 0.30},
        GameArchetype.MIDCORE: {"min": 0.10, "good": 0.25, "max": 0.60},
        GameArchetype.HARDCORE: {"min": 0.20, "good": 0.50, "max": 1.50},
    }

    # Payer conversion expectations by archetype (%)
    PAYER_CONVERSION_THRESHOLDS = {
        GameArchetype.HYPERCASUAL: {"min": 0.5, "good": 2.0, "max": 5.0},
        GameArchetype.CASUAL: {"min": 1.0, "good": 3.0, "max": 8.0},
        GameArchetype.MIDCORE: {"min": 2.0, "good": 5.0, "max": 12.0},
        GameArchetype.HARDCORE: {"min": 3.0, "good": 8.0, "max": 20.0},
    }

    # Trust indicator thresholds by posture
    TRUST_THRESHOLDS = {
        TrustPosture.CONSERVATIVE: {
            "refund_rate_max": 1.0,
            "complaint_rate_max": 0.5,
            "friction_score_max": 4.0,
        },
        TrustPosture.BALANCED: {
            "refund_rate_max": 2.0,
            "complaint_rate_max": 1.0,
            "friction_score_max": 6.0,
        },
        TrustPosture.AGGRESSIVE: {
            "refund_rate_max": 4.0,
            "complaint_rate_max": 2.0,
            "friction_score_max": 8.0,
        },
    }

    # Offer frequency by lifecycle (max per day)
    OFFER_FREQUENCY_THRESHOLDS = {
        LifecycleStage.SOFT_LAUNCH: 3,
        LifecycleStage.GROWTH: 5,
        LifecycleStage.MATURITY: 7,
        LifecycleStage.DECLINE: 6,
    }

    # Whale share thresholds (% of revenue from top 1%)
    WHALE_SHARE_THRESHOLDS = {
        "healthy": 30,
        "elevated": 45,
        "concerning": 55,
        "critical": 70,
    }

    # Economy inflation bounds
    INFLATION_THRESHOLDS = {
        "deflation_warning": 0.95,
        "stable_min": 0.98,
        "stable_max": 1.05,
        "inflation_warning": 1.10,
        "inflation_critical": 1.20,
    }

    def __init__(self):
        self._explanation_steps: list[ExplanationStep] = []
        self._step_counter = 0

    def _add_step(
        self,
        component: str,
        operation: str,
        inputs: dict,
        output: dict,
        rule_applied: Optional[str] = None,
    ) -> None:
        """Add an explanation step for auditability."""
        self._step_counter += 1
        self._explanation_steps.append(
            ExplanationStep(
                step_number=self._step_counter,
                component=component,
                operation=operation,
                inputs=inputs,
                output=output,
                rule_applied=rule_applied,
            )
        )

    def calculate_health_score(
        self, snapshot: StrategySnapshot
    ) -> tuple[float, dict[str, ScoreComponent], list[ExplanationStep]]:
        """
        Calculate the overall health score for a strategy snapshot.

        Returns:
            Tuple of (total_score, component_scores, explanation_steps)
        """
        self._explanation_steps = []
        self._step_counter = 0

        # Calculate each component
        retention = self._score_retention(snapshot)
        monetization = self._score_monetization(snapshot)
        trust = self._score_trust(snapshot)
        economy = self._score_economy(snapshot)

        components = {
            "retention": retention,
            "monetization": monetization,
            "trust": trust,
            "economy": economy,
        }

        total_score = sum(c.score for c in components.values())

        self._add_step(
            component="HealthScorer",
            operation="aggregate_final_score",
            inputs={
                "retention_score": retention.score,
                "monetization_score": monetization.score,
                "trust_score": trust.score,
                "economy_score": economy.score,
            },
            output={"total_health_score": total_score},
        )

        return total_score, components, self._explanation_steps

    def _score_retention(self, snapshot: StrategySnapshot) -> ScoreComponent:
        """Score retention health (0-25 points)."""
        thresholds = self.RETENTION_THRESHOLDS[snapshot.archetype]
        max_score = 25.0

        # Score each retention metric relative to threshold
        d1_ratio = min(snapshot.retention.d1 / thresholds["d1"], 1.5)
        d7_ratio = min(snapshot.retention.d7 / thresholds["d7"], 1.5)
        d30_ratio = min(snapshot.retention.d30 / thresholds["d30"], 1.5)

        # Weighted average (D1 matters most for early signal)
        weighted_ratio = (d1_ratio * 0.4 + d7_ratio * 0.35 + d30_ratio * 0.25)

        # Score is capped at max_score
        score = min(weighted_ratio * (max_score / 1.5), max_score)

        details = {
            "d1_actual": snapshot.retention.d1,
            "d1_threshold": thresholds["d1"],
            "d1_ratio": round(d1_ratio, 3),
            "d7_actual": snapshot.retention.d7,
            "d7_threshold": thresholds["d7"],
            "d7_ratio": round(d7_ratio, 3),
            "d30_actual": snapshot.retention.d30,
            "d30_threshold": thresholds["d30"],
            "d30_ratio": round(d30_ratio, 3),
            "weighted_ratio": round(weighted_ratio, 3),
        }

        self._add_step(
            component="HealthScorer",
            operation="score_retention",
            inputs={
                "archetype": snapshot.archetype.value,
                "retention": {
                    "d1": snapshot.retention.d1,
                    "d7": snapshot.retention.d7,
                    "d30": snapshot.retention.d30,
                },
            },
            output={"score": round(score, 2), "details": details},
            rule_applied="retention_by_archetype",
        )

        return ScoreComponent(
            name="retention",
            score=round(score, 2),
            max_score=max_score,
            details=details,
        )

    def _score_monetization(self, snapshot: StrategySnapshot) -> ScoreComponent:
        """Score monetization balance (0-25 points)."""
        max_score = 25.0

        arpdau_thresholds = self.ARPDAU_THRESHOLDS[snapshot.archetype]
        payer_thresholds = self.PAYER_CONVERSION_THRESHOLDS[snapshot.archetype]

        # ARPDAU score (0-10 points)
        if snapshot.arpdau < arpdau_thresholds["min"]:
            arpdau_score = (snapshot.arpdau / arpdau_thresholds["min"]) * 5
        elif snapshot.arpdau <= arpdau_thresholds["good"]:
            arpdau_score = 5 + (
                (snapshot.arpdau - arpdau_thresholds["min"])
                / (arpdau_thresholds["good"] - arpdau_thresholds["min"])
            ) * 5
        elif snapshot.arpdau <= arpdau_thresholds["max"]:
            arpdau_score = 10  # At or above good is full points
        else:
            # Above max is slightly penalized (may indicate predatory)
            arpdau_score = 8
        arpdau_score = min(max(arpdau_score, 0), 10)

        # Payer conversion score (0-8 points)
        if snapshot.payer_conversion_rate < payer_thresholds["min"]:
            payer_score = (snapshot.payer_conversion_rate / payer_thresholds["min"]) * 4
        elif snapshot.payer_conversion_rate <= payer_thresholds["good"]:
            payer_score = 4 + (
                (snapshot.payer_conversion_rate - payer_thresholds["min"])
                / (payer_thresholds["good"] - payer_thresholds["min"])
            ) * 4
        elif snapshot.payer_conversion_rate <= payer_thresholds["max"]:
            payer_score = 8
        else:
            # Unusually high conversion may indicate manipulation
            payer_score = 6
        payer_score = min(max(payer_score, 0), 8)

        # Whale dependency penalty (0-7 points, higher is better = less dependency)
        whale_thresholds = self.WHALE_SHARE_THRESHOLDS
        if snapshot.whale_share_pct <= whale_thresholds["healthy"]:
            whale_score = 7
        elif snapshot.whale_share_pct <= whale_thresholds["elevated"]:
            whale_score = 5
        elif snapshot.whale_share_pct <= whale_thresholds["concerning"]:
            whale_score = 3
        elif snapshot.whale_share_pct <= whale_thresholds["critical"]:
            whale_score = 1
        else:
            whale_score = 0

        score = arpdau_score + payer_score + whale_score

        details = {
            "arpdau": snapshot.arpdau,
            "arpdau_thresholds": arpdau_thresholds,
            "arpdau_score": round(arpdau_score, 2),
            "payer_conversion_rate": snapshot.payer_conversion_rate,
            "payer_thresholds": payer_thresholds,
            "payer_score": round(payer_score, 2),
            "whale_share_pct": snapshot.whale_share_pct,
            "whale_thresholds": whale_thresholds,
            "whale_score": round(whale_score, 2),
        }

        self._add_step(
            component="HealthScorer",
            operation="score_monetization",
            inputs={
                "archetype": snapshot.archetype.value,
                "arpdau": snapshot.arpdau,
                "payer_conversion_rate": snapshot.payer_conversion_rate,
                "whale_share_pct": snapshot.whale_share_pct,
            },
            output={"score": round(score, 2), "details": details},
            rule_applied="monetization_balance",
        )

        return ScoreComponent(
            name="monetization",
            score=round(score, 2),
            max_score=max_score,
            details=details,
        )

    def _score_trust(self, snapshot: StrategySnapshot) -> ScoreComponent:
        """Score trust health (0-25 points)."""
        max_score = 25.0
        thresholds = self.TRUST_THRESHOLDS[snapshot.trust_posture]

        # Refund rate score (0-10 points)
        if snapshot.refund_rate <= thresholds["refund_rate_max"] * 0.5:
            refund_score = 10
        elif snapshot.refund_rate <= thresholds["refund_rate_max"]:
            refund_score = 10 - (
                (snapshot.refund_rate - thresholds["refund_rate_max"] * 0.5)
                / (thresholds["refund_rate_max"] * 0.5)
            ) * 5
        else:
            # Over threshold
            excess_ratio = snapshot.refund_rate / thresholds["refund_rate_max"]
            refund_score = max(5 - (excess_ratio - 1) * 5, 0)
        refund_score = min(max(refund_score, 0), 10)

        # Complaint rate score (0-8 points)
        if snapshot.complaint_rate <= thresholds["complaint_rate_max"] * 0.5:
            complaint_score = 8
        elif snapshot.complaint_rate <= thresholds["complaint_rate_max"]:
            complaint_score = 8 - (
                (snapshot.complaint_rate - thresholds["complaint_rate_max"] * 0.5)
                / (thresholds["complaint_rate_max"] * 0.5)
            ) * 4
        else:
            excess_ratio = snapshot.complaint_rate / thresholds["complaint_rate_max"]
            complaint_score = max(4 - (excess_ratio - 1) * 4, 0)
        complaint_score = min(max(complaint_score, 0), 8)

        # Friction score (0-7 points, lower friction = higher score)
        if snapshot.friction_score <= thresholds["friction_score_max"] * 0.5:
            friction_score = 7
        elif snapshot.friction_score <= thresholds["friction_score_max"]:
            friction_score = 7 - (
                (snapshot.friction_score - thresholds["friction_score_max"] * 0.5)
                / (thresholds["friction_score_max"] * 0.5)
            ) * 3.5
        else:
            excess_ratio = snapshot.friction_score / thresholds["friction_score_max"]
            friction_score = max(3.5 - (excess_ratio - 1) * 3.5, 0)
        friction_score = min(max(friction_score, 0), 7)

        score = refund_score + complaint_score + friction_score

        details = {
            "trust_posture": snapshot.trust_posture.value,
            "refund_rate": snapshot.refund_rate,
            "refund_threshold": thresholds["refund_rate_max"],
            "refund_score": round(refund_score, 2),
            "complaint_rate": snapshot.complaint_rate,
            "complaint_threshold": thresholds["complaint_rate_max"],
            "complaint_score": round(complaint_score, 2),
            "friction_score_value": snapshot.friction_score,
            "friction_threshold": thresholds["friction_score_max"],
            "friction_score_points": round(friction_score, 2),
        }

        self._add_step(
            component="HealthScorer",
            operation="score_trust",
            inputs={
                "trust_posture": snapshot.trust_posture.value,
                "refund_rate": snapshot.refund_rate,
                "complaint_rate": snapshot.complaint_rate,
                "friction_score": snapshot.friction_score,
            },
            output={"score": round(score, 2), "details": details},
            rule_applied="trust_by_posture",
        )

        return ScoreComponent(
            name="trust",
            score=round(score, 2),
            max_score=max_score,
            details=details,
        )

    def _score_economy(self, snapshot: StrategySnapshot) -> ScoreComponent:
        """Score economy health (0-25 points)."""
        max_score = 25.0
        inflation = self.INFLATION_THRESHOLDS
        offer_threshold = self.OFFER_FREQUENCY_THRESHOLDS[snapshot.lifecycle_stage]

        # Inflation index score (0-15 points)
        if inflation["stable_min"] <= snapshot.economy_inflation_index <= inflation["stable_max"]:
            inflation_score = 15
        elif snapshot.economy_inflation_index < inflation["deflation_warning"]:
            inflation_score = 8  # Deflation is bad
        elif snapshot.economy_inflation_index < inflation["stable_min"]:
            inflation_score = 12  # Slight deflation
        elif snapshot.economy_inflation_index <= inflation["inflation_warning"]:
            inflation_score = 12  # Slight inflation
        elif snapshot.economy_inflation_index <= inflation["inflation_critical"]:
            inflation_score = 6  # Concerning inflation
        else:
            inflation_score = 0  # Critical inflation

        # Offer frequency score (0-10 points)
        if snapshot.offer_frequency_daily <= offer_threshold * 0.7:
            offer_score = 10  # Well under limit
        elif snapshot.offer_frequency_daily <= offer_threshold:
            offer_score = 10 - (
                (snapshot.offer_frequency_daily - offer_threshold * 0.7)
                / (offer_threshold * 0.3)
            ) * 3
        else:
            # Over threshold
            excess_ratio = snapshot.offer_frequency_daily / offer_threshold
            offer_score = max(7 - (excess_ratio - 1) * 7, 0)
        offer_score = min(max(offer_score, 0), 10)

        score = inflation_score + offer_score

        details = {
            "lifecycle_stage": snapshot.lifecycle_stage.value,
            "economy_inflation_index": snapshot.economy_inflation_index,
            "inflation_thresholds": inflation,
            "inflation_score": round(inflation_score, 2),
            "offer_frequency_daily": snapshot.offer_frequency_daily,
            "offer_threshold": offer_threshold,
            "offer_score": round(offer_score, 2),
        }

        self._add_step(
            component="HealthScorer",
            operation="score_economy",
            inputs={
                "lifecycle_stage": snapshot.lifecycle_stage.value,
                "economy_inflation_index": snapshot.economy_inflation_index,
                "offer_frequency_daily": snapshot.offer_frequency_daily,
            },
            output={"score": round(score, 2), "details": details},
            rule_applied="economy_health",
        )

        return ScoreComponent(
            name="economy",
            score=round(score, 2),
            max_score=max_score,
            details=details,
        )

    def calculate_lifecycle_fit(self, snapshot: StrategySnapshot) -> float:
        """
        Calculate how well current metrics fit the declared lifecycle stage.

        Returns a 0-100 score.
        """
        stage = snapshot.lifecycle_stage
        score = 100.0  # Start at perfect fit

        # Lifecycle-specific expectations
        if stage == LifecycleStage.SOFT_LAUNCH:
            # Expect lower ARPDAU, lower conversion, focus on retention
            if snapshot.offer_frequency_daily > 4:
                score -= 20  # Too aggressive for soft launch
            if snapshot.payer_conversion_rate > 8:
                score -= 15  # Unusually high for soft launch

        elif stage == LifecycleStage.GROWTH:
            # Expect improving metrics, moderate monetization
            if snapshot.retention.d7 < 10:
                score -= 25  # Poor retention for growth phase
            if snapshot.offer_frequency_daily > 6:
                score -= 10

        elif stage == LifecycleStage.MATURITY:
            # Expect stable, optimized metrics
            if snapshot.retention.d1 < 30:
                score -= 20
            if snapshot.arpdau < self.ARPDAU_THRESHOLDS[snapshot.archetype]["min"]:
                score -= 15

        elif stage == LifecycleStage.DECLINE:
            # Expect declining retention, possibly aggressive monetization
            if snapshot.offer_frequency_daily > 8:
                score -= 10  # Overly aggressive in decline
            if snapshot.whale_share_pct > 60:
                score -= 15  # Over-reliance on whales in decline

        return max(score, 0)

    def calculate_trust_alignment(self, snapshot: StrategySnapshot) -> float:
        """
        Calculate alignment between declared trust posture and actual behavior.

        Returns a 0-100 score.
        """
        posture = snapshot.trust_posture
        thresholds = self.TRUST_THRESHOLDS[posture]
        score = 100.0

        # Check if actual metrics match declared posture
        refund_ratio = snapshot.refund_rate / thresholds["refund_rate_max"]
        complaint_ratio = snapshot.complaint_rate / thresholds["complaint_rate_max"]
        friction_ratio = snapshot.friction_score / thresholds["friction_score_max"]

        # Penalize exceeding thresholds
        if refund_ratio > 1.0:
            score -= min((refund_ratio - 1.0) * 30, 30)
        if complaint_ratio > 1.0:
            score -= min((complaint_ratio - 1.0) * 30, 30)
        if friction_ratio > 1.0:
            score -= min((friction_ratio - 1.0) * 25, 25)

        # For conservative posture, also penalize being close to limits
        if posture == TrustPosture.CONSERVATIVE:
            if refund_ratio > 0.7:
                score -= 10
            if complaint_ratio > 0.7:
                score -= 10

        return max(score, 0)
