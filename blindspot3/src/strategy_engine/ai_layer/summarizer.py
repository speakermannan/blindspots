"""
AI Narrative Summarizer

OPTIONAL component that generates human-readable summaries of evaluations.
This is STRICTLY an amplification layer - it does NOT affect the deterministic
recommendation output.

IMPORTANT CONSTRAINTS:
- Flag-gated: Only runs when explicitly enabled
- Read-only: Never modifies recommendations or scores
- Transparent: Clearly marked as AI-generated
- Optional: System works fully without this component
"""

from typing import Optional

from ..schemas.snapshot import StrategySnapshot
from ..schemas.recommendation import (
    CurrentPosture,
    DetectedAntipattern,
    Recommendation,
    StrategyRecommendation,
)


class AINarrativeSummarizer:
    """
    Generates AI-assisted narrative summaries.

    This is a flag-gated, optional component that:
    - Summarizes deterministic evaluations into human-readable prose
    - Generates follow-up questions for human reviewers
    - NEVER modifies the underlying deterministic output

    In production, this would integrate with an LLM API.
    The current implementation provides structured summaries without AI.
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the summarizer.

        Args:
            api_key: Optional API key for LLM service (not used in Phase 1)
        """
        self.api_key = api_key
        self._use_llm = api_key is not None

    def generate_narrative(
        self,
        snapshot: StrategySnapshot,
        posture: CurrentPosture,
        antipatterns: list[DetectedAntipattern],
        recommendations: list[Recommendation],
    ) -> str:
        """
        Generate a narrative summary of the evaluation.

        Args:
            snapshot: The evaluated snapshot
            posture: Current posture assessment
            antipatterns: Detected anti-patterns
            recommendations: Generated recommendations

        Returns:
            Human-readable narrative summary
        """
        if self._use_llm:
            return self._generate_with_llm(snapshot, posture, antipatterns, recommendations)
        else:
            return self._generate_structured(snapshot, posture, antipatterns, recommendations)

    def generate_questions(
        self,
        snapshot: StrategySnapshot,
        posture: CurrentPosture,
        antipatterns: list[DetectedAntipattern],
    ) -> list[str]:
        """
        Generate follow-up questions for human reviewers.

        Args:
            snapshot: The evaluated snapshot
            posture: Current posture assessment
            antipatterns: Detected anti-patterns

        Returns:
            List of suggested follow-up questions
        """
        questions = []

        # Questions based on trust alignment
        if posture.trust_alignment < 70:
            questions.append(
                f"The current behavior (trust alignment: {posture.trust_alignment:.0f}%) "
                f"doesn't match the declared '{snapshot.trust_posture.value}' posture. "
                f"Should the posture be updated, or should the strategy be adjusted?"
            )

        # Questions based on lifecycle fit
        if posture.lifecycle_fit < 70:
            questions.append(
                f"Metrics suggest this game may not fit the '{snapshot.lifecycle_stage.value}' "
                f"lifecycle stage (fit: {posture.lifecycle_fit:.0f}%). "
                f"Is the lifecycle classification accurate?"
            )

        # Questions based on anti-patterns
        if antipatterns:
            severe_patterns = [ap for ap in antipatterns if ap.severity.value in ["severe", "critical"]]
            if severe_patterns:
                pattern_names = [ap.pattern_name for ap in severe_patterns[:2]]
                questions.append(
                    f"Severe issues detected ({', '.join(pattern_names)}). "
                    f"What resources can be allocated to address these?"
                )

        # Questions based on component scores
        if posture.retention_score < 12:
            questions.append(
                "Retention is significantly below expectations. "
                "Has there been a recent change to core gameplay or onboarding?"
            )

        if posture.economy_score < 12:
            questions.append(
                "Economy health is concerning. "
                "When was the last economy audit conducted?"
            )

        # Generic strategic questions
        if posture.health_score < 50:
            questions.append(
                "Overall strategy health is critical. "
                "Is this game still strategically important, or should resources be reallocated?"
            )

        return questions[:5]  # Cap at 5 questions

    def _generate_structured(
        self,
        snapshot: StrategySnapshot,
        posture: CurrentPosture,
        antipatterns: list[DetectedAntipattern],
        recommendations: list[Recommendation],
    ) -> str:
        """Generate a structured summary without LLM."""
        sections = []

        # Health assessment
        if posture.health_score >= 80:
            health_desc = "healthy"
            health_context = "The strategy is well-balanced and sustainable."
        elif posture.health_score >= 60:
            health_desc = "moderately healthy"
            health_context = "Some areas need attention but overall trajectory is acceptable."
        elif posture.health_score >= 40:
            health_desc = "concerning"
            health_context = "Multiple issues require prompt attention."
        else:
            health_desc = "critical"
            health_context = "Immediate intervention is recommended."

        sections.append(
            f"**Strategy Assessment**: The {snapshot.archetype.value} game '{snapshot.game_id}' "
            f"in {snapshot.lifecycle_stage.value} phase has {health_desc} strategy health "
            f"(score: {posture.health_score:.1f}/100). {health_context}"
        )

        # Risk summary
        sections.append(
            f"**Risk Level**: {posture.risk_level.value.upper()} "
            f"(Trust alignment: {posture.trust_alignment:.0f}%, "
            f"Lifecycle fit: {posture.lifecycle_fit:.0f}%)"
        )

        # Anti-patterns
        if antipatterns:
            critical = [ap for ap in antipatterns if ap.severity.value == "critical"]
            severe = [ap for ap in antipatterns if ap.severity.value == "severe"]
            warnings = [ap for ap in antipatterns if ap.severity.value in ["warning", "info"]]

            pattern_summary = []
            if critical:
                pattern_summary.append(f"{len(critical)} critical")
            if severe:
                pattern_summary.append(f"{len(severe)} severe")
            if warnings:
                pattern_summary.append(f"{len(warnings)} warning")

            sections.append(
                f"**Detected Issues**: {', '.join(pattern_summary)} anti-pattern(s) found. "
                f"Key concerns: {', '.join(ap.pattern_name for ap in antipatterns[:3])}."
            )
        else:
            sections.append("**Detected Issues**: No significant anti-patterns detected.")

        # Recommendations
        if recommendations:
            top_recs = recommendations[:3]
            rec_items = [f"- {rec.action} ({rec.priority.value} priority)" for rec in top_recs]
            sections.append(
                f"**Top Recommendations**:\n" + "\n".join(rec_items)
            )

            if len(recommendations) > 3:
                sections.append(f"...and {len(recommendations) - 3} more recommendation(s).")

        # Component breakdown
        sections.append(
            f"**Score Breakdown**: Retention: {posture.retention_score:.1f}/25 | "
            f"Monetization: {posture.monetization_score:.1f}/25 | "
            f"Trust: {posture.trust_score:.1f}/25 | "
            f"Economy: {posture.economy_score:.1f}/25"
        )

        return "\n\n".join(sections)

    def _generate_with_llm(
        self,
        snapshot: StrategySnapshot,
        posture: CurrentPosture,
        antipatterns: list[DetectedAntipattern],
        recommendations: list[Recommendation],
    ) -> str:
        """
        Generate narrative using an LLM.

        IMPORTANT: This is a placeholder for Phase 2+.
        The LLM is used ONLY for narrative generation.
        It does NOT affect the deterministic recommendations.
        """
        # In a real implementation, this would call an LLM API
        # For now, fall back to structured generation
        return self._generate_structured(snapshot, posture, antipatterns, recommendations)

    def summarize_full_recommendation(
        self,
        recommendation: StrategyRecommendation,
    ) -> str:
        """
        Generate a complete narrative for a StrategyRecommendation.

        Args:
            recommendation: The complete recommendation object

        Returns:
            Full narrative summary
        """
        # This is a convenience wrapper
        # In practice, you'd extract the snapshot from context
        narrative = []

        narrative.append(f"# Strategy Evaluation Report")
        narrative.append(f"**Evaluation ID**: {recommendation.evaluation_id}")
        narrative.append(f"**Game**: {recommendation.game_id}")
        narrative.append(f"**Timestamp**: {recommendation.timestamp.isoformat()}")
        narrative.append(f"**Ruleset Version**: {recommendation.ruleset_version}")

        if recommendation.shadow_mode:
            narrative.append("\n⚠️ **SHADOW MODE**: This is a simulation - not for production use.")

        narrative.append(f"\n## Health Score: {recommendation.current_posture.health_score:.1f}/100")
        narrative.append(f"Risk Level: **{recommendation.current_posture.risk_level.value.upper()}**")

        if recommendation.detected_antipatterns:
            narrative.append("\n## Detected Anti-Patterns")
            for ap in recommendation.detected_antipatterns:
                narrative.append(f"- **{ap.pattern_name}** ({ap.severity.value}): {ap.description[:100]}...")

        if recommendation.recommendations:
            narrative.append("\n## Recommendations")
            for i, rec in enumerate(recommendation.recommendations, 1):
                narrative.append(f"\n### {i}. {rec.action}")
                narrative.append(f"**Priority**: {rec.priority.value}")
                narrative.append(f"**Rationale**: {rec.rationale}")
                narrative.append(f"**Timeline**: {rec.suggested_timeline}")

        narrative.append(f"\n---\n*Confidence: {recommendation.confidence.score:.0f}%* - {recommendation.confidence.calibration_note}")

        return "\n".join(narrative)
