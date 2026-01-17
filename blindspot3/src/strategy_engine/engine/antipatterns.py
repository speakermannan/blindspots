"""
Anti-Pattern Detection Engine

Detects problematic monetization patterns using explicit threshold rules.
NO machine learning. NO fuzzy matching.
All detections are deterministic and reproducible.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from ..schemas.snapshot import LifecycleStage, StrategySnapshot, TrustPosture
from ..schemas.recommendation import DetectedAntipattern, Severity, ExplanationStep


class AntipatternId(str, Enum):
    """Known anti-pattern identifiers."""
    PREDATORY_LOOP = "PREDATORY_LOOP"
    REWARD_IMBALANCE = "REWARD_IMBALANCE"
    EXCESSIVE_FRICTION = "EXCESSIVE_FRICTION"
    WHALE_DEPENDENCY = "WHALE_DEPENDENCY"
    AGGRESSIVE_MONETIZATION_EARLY = "AGGRESSIVE_MONETIZATION_EARLY"
    TRUST_DRIFT = "TRUST_DRIFT"
    ECONOMY_HYPERINFLATION = "ECONOMY_HYPERINFLATION"
    SESSION_EXHAUSTION = "SESSION_EXHAUSTION"
    CONVERSION_MANIPULATION = "CONVERSION_MANIPULATION"


@dataclass
class AntipatternRule:
    """Definition of an anti-pattern detection rule."""
    pattern_id: AntipatternId
    name: str
    description: str
    default_severity: Severity
    conditions: dict  # Threshold conditions
    context_requirements: Optional[dict] = None  # Optional context filters


class AntipatternDetector:
    """
    Deterministic anti-pattern detection engine.

    Detects problematic monetization patterns based on explicit threshold rules.
    Each detection includes evidence of which thresholds were breached.
    """

    # Anti-pattern rule definitions
    RULES: list[AntipatternRule] = [
        AntipatternRule(
            pattern_id=AntipatternId.PREDATORY_LOOP,
            name="Predatory Monetization Loop",
            description=(
                "High whale dependency combined with high friction and aggressive offers "
                "indicates a predatory loop designed to extract maximum value from "
                "vulnerable players while creating artificial scarcity."
            ),
            default_severity=Severity.CRITICAL,
            conditions={
                "whale_share_pct": {"op": "gt", "value": 50},
                "friction_score": {"op": "gt", "value": 7},
                "offer_frequency_daily": {"op": "gt", "value": 8},
            },
        ),
        AntipatternRule(
            pattern_id=AntipatternId.REWARD_IMBALANCE,
            name="Reward Imbalance",
            description=(
                "Poor retention combined with high payer conversion suggests the game "
                "is optimized to convert players quickly before they churn, indicating "
                "a short-term extractive strategy rather than sustainable engagement."
            ),
            default_severity=Severity.SEVERE,
            conditions={
                "retention.d7": {"op": "lt", "value": 20},
                "payer_conversion_rate": {"op": "gt", "value": 10},
            },
        ),
        AntipatternRule(
            pattern_id=AntipatternId.EXCESSIVE_FRICTION,
            name="Excessive Monetization Friction",
            description=(
                "High friction scores combined with short session lengths indicate "
                "that monetization pressure is driving players away rather than "
                "creating value exchange."
            ),
            default_severity=Severity.SEVERE,
            conditions={
                "friction_score": {"op": "gt", "value": 8},
                "avg_session_length_min": {"op": "lt", "value": 5},
            },
        ),
        AntipatternRule(
            pattern_id=AntipatternId.WHALE_DEPENDENCY,
            name="Whale Dependency",
            description=(
                "Extreme revenue concentration in top spenders creates business risk "
                "and may indicate design that exploits compulsive spending behaviors."
            ),
            default_severity=Severity.SEVERE,
            conditions={
                "whale_share_pct": {"op": "gt", "value": 60},
            },
        ),
        AntipatternRule(
            pattern_id=AntipatternId.AGGRESSIVE_MONETIZATION_EARLY,
            name="Aggressive Monetization in Soft Launch",
            description=(
                "Heavy monetization during soft launch indicates premature optimization "
                "for revenue before product-market fit is established, which typically "
                "leads to poor long-term outcomes."
            ),
            default_severity=Severity.WARNING,
            conditions={
                "offer_frequency_daily": {"op": "gt", "value": 5},
            },
            context_requirements={
                "lifecycle_stage": [LifecycleStage.SOFT_LAUNCH],
            },
        ),
        AntipatternRule(
            pattern_id=AntipatternId.TRUST_DRIFT,
            name="Trust Posture Drift",
            description=(
                "Actual metrics significantly exceed the thresholds for the declared "
                "trust posture, indicating either mislabeling or strategy drift that "
                "should be addressed."
            ),
            default_severity=Severity.WARNING,
            conditions={
                "refund_rate": {"op": "gt", "value": 3.0},  # Will be adjusted by posture
                "complaint_rate": {"op": "gt", "value": 2.0},  # Will be adjusted by posture
            },
            context_requirements={
                "trust_posture": [TrustPosture.CONSERVATIVE],
            },
        ),
        AntipatternRule(
            pattern_id=AntipatternId.ECONOMY_HYPERINFLATION,
            name="Economy Hyperinflation",
            description=(
                "Severe economy inflation indicates loss of control over virtual "
                "currency value, which erodes player trust and devalues purchases."
            ),
            default_severity=Severity.CRITICAL,
            conditions={
                "economy_inflation_index": {"op": "gt", "value": 1.20},
            },
        ),
        AntipatternRule(
            pattern_id=AntipatternId.SESSION_EXHAUSTION,
            name="Session Exhaustion",
            description=(
                "Very short sessions combined with aggressive offers suggests players "
                "are being exhausted by monetization pressure before they can engage "
                "with core gameplay."
            ),
            default_severity=Severity.WARNING,
            conditions={
                "avg_session_length_min": {"op": "lt", "value": 3},
                "offer_frequency_daily": {"op": "gt", "value": 6},
            },
        ),
        AntipatternRule(
            pattern_id=AntipatternId.CONVERSION_MANIPULATION,
            name="Potential Conversion Manipulation",
            description=(
                "Unusually high payer conversion rates may indicate manipulative "
                "design patterns such as forced first purchases or deceptive UI."
            ),
            default_severity=Severity.WARNING,
            conditions={
                "payer_conversion_rate": {"op": "gt", "value": 25},
            },
        ),
    ]

    def __init__(self):
        self._explanation_steps: list[ExplanationStep] = []
        self._step_counter = 0

    def _add_step(
        self,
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
                component="AntipatternDetector",
                operation=operation,
                inputs=inputs,
                output=output,
                rule_applied=rule_applied,
            )
        )

    def detect_antipatterns(
        self,
        snapshot: StrategySnapshot,
        step_offset: int = 0,
    ) -> tuple[list[DetectedAntipattern], list[ExplanationStep]]:
        """
        Detect anti-patterns in a strategy snapshot.

        Args:
            snapshot: The strategy snapshot to analyze
            step_offset: Offset for step numbering (for combined traces)

        Returns:
            Tuple of (detected_antipatterns, explanation_steps)
        """
        self._explanation_steps = []
        self._step_counter = step_offset

        detected = []

        for rule in self.RULES:
            result = self._evaluate_rule(snapshot, rule)
            if result is not None:
                detected.append(result)

        self._add_step(
            operation="summarize_detections",
            inputs={"total_rules_evaluated": len(self.RULES)},
            output={
                "antipatterns_detected": len(detected),
                "pattern_ids": [d.pattern_id for d in detected],
            },
        )

        return detected, self._explanation_steps

    def _evaluate_rule(
        self,
        snapshot: StrategySnapshot,
        rule: AntipatternRule,
    ) -> Optional[DetectedAntipattern]:
        """
        Evaluate a single anti-pattern rule against the snapshot.

        Returns DetectedAntipattern if triggered, None otherwise.
        """
        # Check context requirements first
        if rule.context_requirements:
            if not self._check_context(snapshot, rule.context_requirements):
                self._add_step(
                    operation="skip_rule_context_mismatch",
                    inputs={
                        "pattern_id": rule.pattern_id.value,
                        "context_requirements": str(rule.context_requirements),
                    },
                    output={"skipped": True, "reason": "context_mismatch"},
                    rule_applied=rule.pattern_id.value,
                )
                return None

        # Evaluate all conditions
        breached = []
        evidence = {}

        for metric_path, condition in rule.conditions.items():
            actual_value = self._get_metric_value(snapshot, metric_path)
            threshold = condition["value"]
            operator = condition["op"]

            is_breached = self._check_threshold(actual_value, operator, threshold)

            evidence[metric_path] = {
                "actual": actual_value,
                "threshold": threshold,
                "operator": operator,
                "breached": is_breached,
            }

            if is_breached:
                breached.append(f"{metric_path} {operator} {threshold} (actual: {actual_value})")

        # All conditions must be met for the anti-pattern to trigger
        if len(breached) == len(rule.conditions):
            # Determine severity (may be modified by context)
            severity = self._determine_severity(snapshot, rule)

            threshold_description = "; ".join(breached)

            self._add_step(
                operation="antipattern_detected",
                inputs={
                    "pattern_id": rule.pattern_id.value,
                    "conditions": rule.conditions,
                },
                output={
                    "detected": True,
                    "severity": severity.value,
                    "evidence": evidence,
                },
                rule_applied=rule.pattern_id.value,
            )

            return DetectedAntipattern(
                pattern_id=rule.pattern_id.value,
                pattern_name=rule.name,
                severity=severity,
                evidence=evidence,
                threshold_breached=threshold_description,
                description=rule.description,
            )
        else:
            self._add_step(
                operation="antipattern_not_triggered",
                inputs={
                    "pattern_id": rule.pattern_id.value,
                    "conditions_count": len(rule.conditions),
                },
                output={
                    "detected": False,
                    "breached_count": len(breached),
                    "evidence": evidence,
                },
                rule_applied=rule.pattern_id.value,
            )
            return None

    def _check_context(self, snapshot: StrategySnapshot, requirements: dict) -> bool:
        """Check if snapshot matches context requirements."""
        for field, allowed_values in requirements.items():
            actual = getattr(snapshot, field, None)
            if actual not in allowed_values:
                return False
        return True

    def _get_metric_value(self, snapshot: StrategySnapshot, path: str) -> float:
        """Get a metric value from the snapshot by dot-notation path."""
        parts = path.split(".")
        value = snapshot

        for part in parts:
            if hasattr(value, part):
                value = getattr(value, part)
            else:
                raise ValueError(f"Invalid metric path: {path}")

        return float(value)

    def _check_threshold(
        self,
        actual: float,
        operator: str,
        threshold: float,
    ) -> bool:
        """Check if a value breaches a threshold."""
        if operator == "gt":
            return actual > threshold
        elif operator == "gte":
            return actual >= threshold
        elif operator == "lt":
            return actual < threshold
        elif operator == "lte":
            return actual <= threshold
        elif operator == "eq":
            return actual == threshold
        else:
            raise ValueError(f"Unknown operator: {operator}")

    def _determine_severity(
        self,
        snapshot: StrategySnapshot,
        rule: AntipatternRule,
    ) -> Severity:
        """Determine severity based on rule and context."""
        severity = rule.default_severity

        # Elevate severity for conservative posture violations
        if (
            snapshot.trust_posture == TrustPosture.CONSERVATIVE
            and rule.pattern_id
            in [
                AntipatternId.TRUST_DRIFT,
                AntipatternId.PREDATORY_LOOP,
                AntipatternId.WHALE_DEPENDENCY,
            ]
        ):
            if severity == Severity.WARNING:
                severity = Severity.SEVERE
            elif severity == Severity.SEVERE:
                severity = Severity.CRITICAL

        # Reduce severity for aggressive posture (expected behavior)
        if (
            snapshot.trust_posture == TrustPosture.AGGRESSIVE
            and rule.pattern_id
            in [
                AntipatternId.EXCESSIVE_FRICTION,
                AntipatternId.SESSION_EXHAUSTION,
            ]
        ):
            if severity == Severity.SEVERE:
                severity = Severity.WARNING
            elif severity == Severity.CRITICAL:
                severity = Severity.SEVERE

        return severity

    def get_rule_definitions(self) -> list[dict]:
        """Get all rule definitions for documentation/audit purposes."""
        return [
            {
                "pattern_id": rule.pattern_id.value,
                "name": rule.name,
                "description": rule.description,
                "default_severity": rule.default_severity.value,
                "conditions": rule.conditions,
                "context_requirements": (
                    {k: [v.value for v in vals] for k, vals in rule.context_requirements.items()}
                    if rule.context_requirements
                    else None
                ),
            }
            for rule in self.RULES
        ]
