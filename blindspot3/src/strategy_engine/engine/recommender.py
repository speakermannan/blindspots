"""
Recommendation Generator

Generates bounded strategic recommendations based on detected anti-patterns
and health scores. Recommendations are templates that require human approval.
NO automatic execution. NO write-back.
"""

from dataclasses import dataclass
from typing import Optional

from ..schemas.snapshot import LifecycleStage, StrategySnapshot, TrustPosture
from ..schemas.recommendation import (
    DetectedAntipattern,
    Priority,
    Recommendation,
    Severity,
    ExplanationStep,
)
from .antipatterns import AntipatternId


@dataclass
class RecommendationTemplate:
    """Template for generating a recommendation."""
    action_id: str
    action: str
    rationale: str
    expected_impact: str
    risk_if_ignored: str
    default_priority: Priority
    applicable_patterns: list[AntipatternId]
    applicable_archetypes: Optional[list[str]] = None
    applicable_lifecycle_stages: Optional[list[LifecycleStage]] = None


class RecommendationGenerator:
    """
    Generates bounded strategic recommendations.

    Recommendations are:
    - Derived from deterministic rules (anti-patterns + health scores)
    - Bounded to maximum 5 recommendations
    - Prioritized by severity and lifecycle context
    - Require human approval before implementation
    """

    # Maximum recommendations to return
    MAX_RECOMMENDATIONS = 5

    # Recommendation templates mapped to anti-patterns
    TEMPLATES: list[RecommendationTemplate] = [
        RecommendationTemplate(
            action_id="REDUCE_WHALE_DEPENDENCY",
            action="Diversify revenue sources to reduce whale dependency below 50%",
            rationale=(
                "Heavy reliance on top spenders creates business risk and may indicate "
                "design patterns that exploit vulnerable players. A healthier distribution "
                "improves sustainability and regulatory compliance."
            ),
            expected_impact=(
                "Reduced business risk from whale churn, improved player sentiment, "
                "more predictable revenue, better regulatory posture."
            ),
            risk_if_ignored=(
                "Revenue volatility, potential regulatory scrutiny, reputational damage, "
                "and player community backlash."
            ),
            default_priority=Priority.HIGH,
            applicable_patterns=[
                AntipatternId.WHALE_DEPENDENCY,
                AntipatternId.PREDATORY_LOOP,
            ],
        ),
        RecommendationTemplate(
            action_id="REDUCE_FRICTION",
            action="Reduce monetization friction score to acceptable levels for declared posture",
            rationale=(
                "High friction is driving players away before they can form engagement habits. "
                "Reducing pressure allows core gameplay to create value that players want to pay for."
            ),
            expected_impact=(
                "Improved retention, longer session lengths, better player sentiment, "
                "and potentially higher lifetime value through sustained engagement."
            ),
            risk_if_ignored=(
                "Continued retention decline, negative reviews, reduced organic growth, "
                "and potential classification as predatory."
            ),
            default_priority=Priority.HIGH,
            applicable_patterns=[
                AntipatternId.EXCESSIVE_FRICTION,
                AntipatternId.SESSION_EXHAUSTION,
            ],
        ),
        RecommendationTemplate(
            action_id="REDUCE_OFFER_FREQUENCY",
            action="Reduce daily offer frequency to match lifecycle stage expectations",
            rationale=(
                "Excessive offers fatigue players and signal desperation. "
                "Right-sizing offer frequency improves player experience and offer effectiveness."
            ),
            expected_impact=(
                "Better offer conversion rates, improved player sentiment, "
                "reduced complaint rates, and more sustainable engagement."
            ),
            risk_if_ignored=(
                "Continued offer fatigue, declining conversion rates, increased complaints, "
                "and accelerated player churn."
            ),
            default_priority=Priority.MEDIUM,
            applicable_patterns=[
                AntipatternId.AGGRESSIVE_MONETIZATION_EARLY,
                AntipatternId.SESSION_EXHAUSTION,
                AntipatternId.PREDATORY_LOOP,
            ],
        ),
        RecommendationTemplate(
            action_id="IMPROVE_RETENTION_FIRST",
            action="Focus on retention improvements before monetization optimization",
            rationale=(
                "High conversion with poor retention indicates extractive design. "
                "Fixing retention first builds a sustainable player base worth monetizing."
            ),
            expected_impact=(
                "Higher lifetime value through longer player relationships, "
                "better word-of-mouth, and more stable revenue."
            ),
            risk_if_ignored=(
                "Continued churn spiral, unsustainable customer acquisition costs, "
                "and reputation as a low-quality or predatory game."
            ),
            default_priority=Priority.URGENT,
            applicable_patterns=[AntipatternId.REWARD_IMBALANCE],
        ),
        RecommendationTemplate(
            action_id="REALIGN_TRUST_POSTURE",
            action="Either adjust declared trust posture or reduce aggressive metrics",
            rationale=(
                "Current behavior does not match declared trust posture. "
                "This misalignment creates confusion and potential compliance issues."
            ),
            expected_impact=(
                "Clear internal alignment, accurate external positioning, "
                "and appropriate expectation setting with stakeholders."
            ),
            risk_if_ignored=(
                "Internal confusion, stakeholder mistrust, potential regulatory issues "
                "if posture claims don't match reality."
            ),
            default_priority=Priority.MEDIUM,
            applicable_patterns=[AntipatternId.TRUST_DRIFT],
        ),
        RecommendationTemplate(
            action_id="STABILIZE_ECONOMY",
            action="Implement economy stabilization measures to control inflation",
            rationale=(
                "Hyperinflation erodes the value of past purchases and player trust. "
                "Immediate intervention is needed to prevent economic collapse."
            ),
            expected_impact=(
                "Restored player confidence in purchase value, stable economy, "
                "and preserved lifetime value of existing players."
            ),
            risk_if_ignored=(
                "Complete economic collapse, mass refund requests, player exodus, "
                "and severe reputational damage."
            ),
            default_priority=Priority.URGENT,
            applicable_patterns=[AntipatternId.ECONOMY_HYPERINFLATION],
        ),
        RecommendationTemplate(
            action_id="REVIEW_CONVERSION_DESIGN",
            action="Audit conversion funnel for manipulative patterns",
            rationale=(
                "Unusually high conversion rates warrant investigation. "
                "If driven by manipulative design, it poses regulatory and reputational risk."
            ),
            expected_impact=(
                "Clear understanding of conversion drivers, identification of any "
                "problematic patterns, and proactive risk mitigation."
            ),
            risk_if_ignored=(
                "Potential regulatory action, player complaints, and sudden "
                "policy enforcement by platforms."
            ),
            default_priority=Priority.MEDIUM,
            applicable_patterns=[AntipatternId.CONVERSION_MANIPULATION],
        ),
        # Generic health-based recommendations (not tied to specific anti-patterns)
        RecommendationTemplate(
            action_id="IMPROVE_RETENTION_METRICS",
            action="Investigate and address retention decline",
            rationale=(
                "Retention metrics are below expected thresholds for this archetype. "
                "This is the foundation of sustainable monetization."
            ),
            expected_impact=(
                "Larger active player base, improved monetization potential, "
                "and better unit economics."
            ),
            risk_if_ignored=(
                "Shrinking player base, increasing CAC, and eventual revenue decline."
            ),
            default_priority=Priority.HIGH,
            applicable_patterns=[],  # Health score trigger
        ),
        RecommendationTemplate(
            action_id="OPTIMIZE_MONETIZATION_BALANCE",
            action="Review monetization balance for archetype fit",
            rationale=(
                "Monetization metrics are outside expected ranges for this game archetype. "
                "Alignment with archetype norms improves sustainability."
            ),
            expected_impact=(
                "Better conversion efficiency, appropriate ARPDAU, "
                "and sustainable revenue model."
            ),
            risk_if_ignored=(
                "Sub-optimal revenue or player exploitation depending on direction of misalignment."
            ),
            default_priority=Priority.MEDIUM,
            applicable_patterns=[],  # Health score trigger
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
                component="RecommendationGenerator",
                operation=operation,
                inputs=inputs,
                output=output,
                rule_applied=rule_applied,
            )
        )

    def generate_recommendations(
        self,
        snapshot: StrategySnapshot,
        antipatterns: list[DetectedAntipattern],
        health_score: float,
        component_scores: dict,
        step_offset: int = 0,
    ) -> tuple[list[Recommendation], list[ExplanationStep]]:
        """
        Generate bounded recommendations based on detected issues.

        Args:
            snapshot: The strategy snapshot
            antipatterns: Detected anti-patterns
            health_score: Overall health score
            component_scores: Individual component scores
            step_offset: Offset for step numbering

        Returns:
            Tuple of (recommendations, explanation_steps)
        """
        self._explanation_steps = []
        self._step_counter = step_offset

        recommendations = []

        # First, generate recommendations from anti-patterns
        for antipattern in antipatterns:
            recs = self._recommendations_for_antipattern(snapshot, antipattern)
            recommendations.extend(recs)

        # Then, add health-based recommendations if needed
        health_recs = self._recommendations_from_health(
            snapshot, health_score, component_scores
        )
        recommendations.extend(health_recs)

        # Deduplicate by action_id
        seen_ids = set()
        unique_recs = []
        for rec in recommendations:
            if rec.action_id not in seen_ids:
                seen_ids.add(rec.action_id)
                unique_recs.append(rec)

        # Sort by priority and truncate
        priority_order = {
            Priority.URGENT: 0,
            Priority.HIGH: 1,
            Priority.MEDIUM: 2,
            Priority.LOW: 3,
        }
        unique_recs.sort(key=lambda r: priority_order[r.priority])
        final_recs = unique_recs[: self.MAX_RECOMMENDATIONS]

        self._add_step(
            operation="finalize_recommendations",
            inputs={
                "total_generated": len(recommendations),
                "after_dedup": len(unique_recs),
            },
            output={
                "final_count": len(final_recs),
                "action_ids": [r.action_id for r in final_recs],
                "priorities": [r.priority.value for r in final_recs],
            },
        )

        return final_recs, self._explanation_steps

    def _recommendations_for_antipattern(
        self,
        snapshot: StrategySnapshot,
        antipattern: DetectedAntipattern,
    ) -> list[Recommendation]:
        """Generate recommendations for a specific anti-pattern."""
        recommendations = []
        pattern_id = AntipatternId(antipattern.pattern_id)

        for template in self.TEMPLATES:
            if pattern_id not in template.applicable_patterns:
                continue

            # Check archetype applicability
            if template.applicable_archetypes is not None:
                if snapshot.archetype.value not in template.applicable_archetypes:
                    continue

            # Check lifecycle applicability
            if template.applicable_lifecycle_stages is not None:
                if snapshot.lifecycle_stage not in template.applicable_lifecycle_stages:
                    continue

            # Adjust priority based on severity
            priority = self._adjust_priority(template.default_priority, antipattern.severity)

            rec = Recommendation(
                action_id=template.action_id,
                priority=priority,
                action=template.action,
                rationale=template.rationale,
                expected_impact=template.expected_impact,
                risk_if_ignored=template.risk_if_ignored,
                requires_approval=True,
                suggested_timeline=self._timeline_for_priority(priority),
            )
            recommendations.append(rec)

            self._add_step(
                operation="recommendation_from_antipattern",
                inputs={
                    "pattern_id": antipattern.pattern_id,
                    "template_id": template.action_id,
                    "severity": antipattern.severity.value,
                },
                output={
                    "action_id": rec.action_id,
                    "priority": rec.priority.value,
                },
                rule_applied=f"antipattern_to_recommendation:{pattern_id.value}",
            )

        return recommendations

    def _recommendations_from_health(
        self,
        snapshot: StrategySnapshot,
        health_score: float,
        component_scores: dict,
    ) -> list[Recommendation]:
        """Generate recommendations based on health scores."""
        recommendations = []

        # Low retention score
        if "retention" in component_scores:
            retention_score = component_scores["retention"].score
            if retention_score < 15:  # Below 60% of max
                for template in self.TEMPLATES:
                    if template.action_id == "IMPROVE_RETENTION_METRICS":
                        rec = Recommendation(
                            action_id=template.action_id,
                            priority=template.default_priority,
                            action=template.action,
                            rationale=template.rationale,
                            expected_impact=template.expected_impact,
                            risk_if_ignored=template.risk_if_ignored,
                            requires_approval=True,
                            suggested_timeline=self._timeline_for_priority(
                                template.default_priority
                            ),
                        )
                        recommendations.append(rec)

                        self._add_step(
                            operation="recommendation_from_health",
                            inputs={
                                "component": "retention",
                                "score": retention_score,
                                "threshold": 15,
                            },
                            output={"action_id": rec.action_id},
                            rule_applied="low_retention_score",
                        )
                        break

        # Low monetization score
        if "monetization" in component_scores:
            monetization_score = component_scores["monetization"].score
            if monetization_score < 12:  # Below ~50% of max
                for template in self.TEMPLATES:
                    if template.action_id == "OPTIMIZE_MONETIZATION_BALANCE":
                        rec = Recommendation(
                            action_id=template.action_id,
                            priority=template.default_priority,
                            action=template.action,
                            rationale=template.rationale,
                            expected_impact=template.expected_impact,
                            risk_if_ignored=template.risk_if_ignored,
                            requires_approval=True,
                            suggested_timeline=self._timeline_for_priority(
                                template.default_priority
                            ),
                        )
                        recommendations.append(rec)

                        self._add_step(
                            operation="recommendation_from_health",
                            inputs={
                                "component": "monetization",
                                "score": monetization_score,
                                "threshold": 12,
                            },
                            output={"action_id": rec.action_id},
                            rule_applied="low_monetization_score",
                        )
                        break

        return recommendations

    def _adjust_priority(self, base_priority: Priority, severity: Severity) -> Priority:
        """Adjust priority based on anti-pattern severity."""
        priority_escalation = {
            (Priority.LOW, Severity.CRITICAL): Priority.HIGH,
            (Priority.LOW, Severity.SEVERE): Priority.MEDIUM,
            (Priority.MEDIUM, Severity.CRITICAL): Priority.URGENT,
            (Priority.MEDIUM, Severity.SEVERE): Priority.HIGH,
            (Priority.HIGH, Severity.CRITICAL): Priority.URGENT,
        }
        return priority_escalation.get((base_priority, severity), base_priority)

    def _timeline_for_priority(self, priority: Priority) -> str:
        """Determine suggested timeline based on priority."""
        timelines = {
            Priority.URGENT: "immediate_review",
            Priority.HIGH: "review_within_48_hours",
            Priority.MEDIUM: "review_within_7_days",
            Priority.LOW: "review_within_30_days",
        }
        return timelines[priority]

    def get_template_definitions(self) -> list[dict]:
        """Get all template definitions for documentation/audit purposes."""
        return [
            {
                "action_id": t.action_id,
                "action": t.action,
                "default_priority": t.default_priority.value,
                "applicable_patterns": [p.value for p in t.applicable_patterns],
            }
            for t in self.TEMPLATES
        ]


class LifecycleBaselineRecommendationGenerator:
    """
    Generates baseline recommendations that ALWAYS apply based on lifecycle stage.

    TASK B: Even healthy games must produce "monitor/validate/guardrail" actions.
    These are deterministic and reproducible based on lifecycle_stage and trust_posture.
    """

    # Baseline recommendations by lifecycle stage
    BASELINE_TEMPLATES = {
        "soft_launch": [
            {
                "action_id": "VALIDATE_RETENTION_COHORTS",
                "action": "Validate D1/D7/D30 retention stability weekly vs archetype baseline before scaling monetization",
                "rationale": (
                    "In soft launch, retention patterns are not yet validated. "
                    "Weekly cohort tracking ensures early signals are stable before committing resources."
                ),
                "expected_impact": (
                    "Early detection of retention issues, confident scaling decisions, "
                    "and prevention of premature monetization that could harm growth."
                ),
                "risk_if_ignored": (
                    "Scaling monetization on unstable retention could accelerate churn "
                    "and waste marketing spend on a leaky funnel."
                ),
                "priority": Priority.HIGH,
                "evidence_fields": ["lifecycle_stage", "retention.d1", "retention.d7", "retention.d30"],
            },
            {
                "action_id": "SET_TRUST_EARLY_WARNINGS",
                "action": "Monitor refund_rate + complaint_rate with alert bands as early trust drift signals",
                "rationale": (
                    "Trust metrics in soft launch establish baseline expectations. "
                    "Setting alert bands early catches drift before it becomes critical."
                ),
                "expected_impact": (
                    "Early warning system for player trust issues, "
                    "proactive intervention before complaints escalate."
                ),
                "risk_if_ignored": (
                    "Trust issues may compound undetected, leading to sudden review bombing "
                    "or platform policy violations."
                ),
                "priority": Priority.MEDIUM,
                "evidence_fields": ["lifecycle_stage", "trust_posture", "refund_rate", "complaint_rate"],
            },
            {
                "action_id": "MAINTAIN_CONSERVATIVE_OFFER_PACE",
                "action": "Keep offer_frequency_daily within conservative band until D7 retention stabilizes",
                "rationale": (
                    "Aggressive monetization in soft launch can poison early user cohorts. "
                    "Conservative pacing protects retention while testing monetization appetite."
                ),
                "expected_impact": (
                    "Protected retention metrics, cleaner A/B test results, "
                    "and preserved option to increase pace after validation."
                ),
                "risk_if_ignored": (
                    "Early cohorts may churn from offer fatigue, skewing retention data "
                    "and potentially killing organic growth potential."
                ),
                "priority": Priority.MEDIUM,
                "evidence_fields": ["lifecycle_stage", "offer_frequency_daily", "retention.d7"],
            },
            {
                "action_id": "DEFINE_SCALE_CRITERIA",
                "action": "Define target bands for payer_conversion_rate and whale_share_pct before growth ramp",
                "rationale": (
                    "Clear success criteria prevent premature scaling and ensure "
                    "the monetization model is healthy before growth investment."
                ),
                "expected_impact": (
                    "Objective go/no-go criteria for growth phase, "
                    "alignment across stakeholders on what success looks like."
                ),
                "risk_if_ignored": (
                    "Scaling decisions made on incomplete data or pressure, "
                    "potentially locking in an unhealthy monetization model."
                ),
                "priority": Priority.MEDIUM,
                "evidence_fields": ["lifecycle_stage", "payer_conversion_rate", "whale_share_pct"],
            },
        ],
        "growth": [
            {
                "action_id": "MONITOR_WHALE_CONCENTRATION",
                "action": "Track whale_share_pct trend and set guardrails before concentration becomes risky",
                "rationale": (
                    "Growth phase often sees whale concentration increase. "
                    "Proactive monitoring prevents dependency before it's structural."
                ),
                "expected_impact": (
                    "Early detection of unhealthy revenue concentration, "
                    "time to diversify before it becomes a business risk."
                ),
                "risk_if_ignored": (
                    "Whale dependency may become structural and difficult to unwind, "
                    "creating existential risk if whales churn."
                ),
                "priority": Priority.HIGH,
                "evidence_fields": ["lifecycle_stage", "whale_share_pct"],
            },
            {
                "action_id": "TRACK_MONETIZATION_EFFICIENCY",
                "action": "Monitor ARPDAU/retention ratio to ensure monetization scales with engagement",
                "rationale": (
                    "Healthy growth sees monetization and engagement grow together. "
                    "Divergence signals extraction that will eventually hurt growth."
                ),
                "expected_impact": (
                    "Sustainable unit economics, predictable LTV, "
                    "and confidence in marketing spend efficiency."
                ),
                "risk_if_ignored": (
                    "Marketing may scale acquisition while monetization extracts too fast, "
                    "leading to declining cohort quality."
                ),
                "priority": Priority.MEDIUM,
                "evidence_fields": ["lifecycle_stage", "arpdau", "retention.d30"],
            },
            {
                "action_id": "VALIDATE_TRUST_POSTURE_FIT",
                "action": "Ensure trust_posture declaration matches actual monetization behavior",
                "rationale": (
                    "Growth phase is when monetization pressure increases. "
                    "Regular trust posture validation prevents drift."
                ),
                "expected_impact": (
                    "Consistent player experience, accurate stakeholder expectations, "
                    "and proactive compliance."
                ),
                "risk_if_ignored": (
                    "Trust drift may trigger sudden player backlash or regulatory attention "
                    "during a growth phase when visibility is highest."
                ),
                "priority": Priority.MEDIUM,
                "evidence_fields": ["lifecycle_stage", "trust_posture", "friction_score"],
            },
        ],
        "maturity": [
            {
                "action_id": "MAINTAIN_ECONOMY_HEALTH",
                "action": "Monitor economy_inflation_index and maintain within sustainable bounds",
                "rationale": (
                    "Mature economies are at risk of inflation from content accumulation. "
                    "Proactive monitoring prevents economic collapse."
                ),
                "expected_impact": (
                    "Stable currency value, preserved purchase value, "
                    "and sustainable long-term economy."
                ),
                "risk_if_ignored": (
                    "Economy inflation may accelerate, devaluing past purchases "
                    "and triggering mass player exodus."
                ),
                "priority": Priority.MEDIUM,
                "evidence_fields": ["lifecycle_stage", "economy_inflation_index"],
            },
            {
                "action_id": "OPTIMIZE_OFFER_EFFECTIVENESS",
                "action": "Track offer conversion rates and refresh creative to maintain engagement",
                "rationale": (
                    "Mature players develop offer blindness. "
                    "Regular optimization maintains monetization efficiency."
                ),
                "expected_impact": (
                    "Sustained revenue from existing players, "
                    "efficient marketing spend, and reduced churn."
                ),
                "risk_if_ignored": (
                    "Declining offer effectiveness leads to revenue pressure, "
                    "which may trigger aggressive tactics that hurt trust."
                ),
                "priority": Priority.LOW,
                "evidence_fields": ["lifecycle_stage", "offer_frequency_daily", "payer_conversion_rate"],
            },
        ],
        "decline": [
            {
                "action_id": "PROTECT_LOYAL_PLAYERS",
                "action": "Ensure monetization does not exploit remaining loyal players",
                "rationale": (
                    "Decline phase may tempt extraction. "
                    "Protecting loyalists preserves reputation and IP value."
                ),
                "expected_impact": (
                    "Maintained player trust, positive legacy, "
                    "and preserved IP value for future projects."
                ),
                "risk_if_ignored": (
                    "Reputation damage that follows the studio to future projects, "
                    "player community backlash, and potential regulatory issues."
                ),
                "priority": Priority.HIGH,
                "evidence_fields": ["lifecycle_stage", "trust_posture", "refund_rate"],
            },
            {
                "action_id": "PLAN_GRACEFUL_SUNSET",
                "action": "Define sunset criteria and player communication strategy",
                "rationale": (
                    "Clear sunset planning protects players and studio reputation. "
                    "Uncertainty breeds distrust and accelerates decline."
                ),
                "expected_impact": (
                    "Orderly transition, maintained player goodwill, "
                    "and professional reputation intact."
                ),
                "risk_if_ignored": (
                    "Chaotic shutdown, player anger, potential legal issues "
                    "around unfulfilled purchases."
                ),
                "priority": Priority.MEDIUM,
                "evidence_fields": ["lifecycle_stage", "health_score"],
            },
        ],
    }

    def generate_baseline_recommendations(
        self,
        snapshot: StrategySnapshot,
        health_score: float,
    ) -> list[Recommendation]:
        """
        Generate baseline recommendations for the given lifecycle stage.

        These are ALWAYS emitted regardless of health score or anti-patterns.
        They represent monitor/validate/guardrail actions appropriate for the stage.

        Args:
            snapshot: The strategy snapshot
            health_score: Overall health score (for evidence)

        Returns:
            List of baseline recommendations
        """
        lifecycle_stage = snapshot.lifecycle_stage.value
        templates = self.BASELINE_TEMPLATES.get(lifecycle_stage, [])

        recommendations = []
        for template in templates:
            # Build evidence dict from snapshot
            evidence = {"lifecycle_stage": lifecycle_stage}
            for field in template.get("evidence_fields", []):
                if field == "lifecycle_stage":
                    continue
                elif field == "trust_posture":
                    evidence[field] = snapshot.trust_posture.value
                elif field == "retention.d1":
                    evidence[field] = snapshot.retention.d1
                elif field == "retention.d7":
                    evidence[field] = snapshot.retention.d7
                elif field == "retention.d30":
                    evidence[field] = snapshot.retention.d30
                elif field == "health_score":
                    evidence[field] = health_score
                elif hasattr(snapshot, field):
                    evidence[field] = getattr(snapshot, field)

            # Create recommendation with evidence in rationale
            evidence_str = ", ".join(f"{k}={v}" for k, v in evidence.items())
            rationale_with_evidence = (
                f"{template['rationale']} "
                f"[Evidence: {evidence_str}]"
            )

            rec = Recommendation(
                action_id=template["action_id"],
                priority=template["priority"],
                action=template["action"],
                rationale=rationale_with_evidence,
                expected_impact=template["expected_impact"],
                risk_if_ignored=template["risk_if_ignored"],
                requires_approval=True,
                suggested_timeline="review_within_7_days",
            )
            recommendations.append(rec)

        return recommendations
