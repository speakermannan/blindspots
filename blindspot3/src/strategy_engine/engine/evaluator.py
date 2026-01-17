"""
Strategy Evaluator

Main orchestrator that combines scoring, anti-pattern detection, and
recommendation generation into a single evaluation flow.

This is the primary entry point for strategy evaluation.
"""

import hashlib
import json
import uuid
from datetime import datetime
from typing import Optional

from ..schemas.snapshot import StrategySnapshot
from ..schemas.recommendation import (
    AIStatus,
    Confidence,
    CurrentPosture,
    RiskLevel,
    StrategyRecommendation,
)
from ..schemas.audit import AuditAction, AuditLogEntry
from ..schemas.ai_narrative import AIAuditInfo

import logging

logger = logging.getLogger(__name__)
from .scoring import HealthScorer
from .antipatterns import AntipatternDetector
from .recommender import RecommendationGenerator, LifecycleBaselineRecommendationGenerator


class StrategyEvaluator:
    """
    Main strategy evaluation orchestrator.

    Combines:
    - Health scoring (deterministic)
    - Anti-pattern detection (deterministic)
    - Recommendation generation (deterministic, bounded)

    All operations are logged for auditability.
    """

    RULESET_VERSION = "1.0.0"

    def __init__(
        self,
        shadow_mode: bool = False,
        enable_ai_narrative: bool = False,
        ai_provider: Optional[str] = None,
        ai_api_key: Optional[str] = None,
    ):
        """
        Initialize the strategy evaluator.

        Args:
            shadow_mode: If True, marks all outputs as simulation-only
            enable_ai_narrative: If True, enables optional AI summaries (flag-gated, off by default)
            ai_provider: AI provider name ("openai" or "mock"). Default is "mock".
            ai_api_key: API key for the AI provider (required for "openai")
        """
        self.shadow_mode = shadow_mode
        self.enable_ai_narrative = enable_ai_narrative
        self._ai_provider = ai_provider or "mock"
        self._ai_api_key = ai_api_key

        self.scorer = HealthScorer()
        self.detector = AntipatternDetector()
        self.recommender = RecommendationGenerator()
        self.baseline_recommender = LifecycleBaselineRecommendationGenerator()

        self._audit_logs: list[AuditLogEntry] = []
        self._ai_adapter = None  # Lazy initialization

    def evaluate(self, snapshot: StrategySnapshot) -> StrategyRecommendation:
        """
        Evaluate a strategy snapshot and produce recommendations.

        This is the main entry point for strategy evaluation.
        The entire process is deterministic and auditable.

        Args:
            snapshot: The strategy snapshot to evaluate

        Returns:
            StrategyRecommendation with posture assessment, anti-patterns,
            and bounded recommendations
        """
        evaluation_id = f"eval-{uuid.uuid4().hex[:12]}"
        start_time = datetime.utcnow()

        # Log evaluation start
        self._log_audit(
            action=AuditAction.EVALUATION_STARTED,
            evaluation_id=evaluation_id,
            game_id=snapshot.game_id,
            details={"snapshot_id": snapshot.snapshot_id, "shadow_mode": self.shadow_mode},
        )

        try:
            # Step 1: Calculate health scores
            health_score, component_scores, scoring_steps = self.scorer.calculate_health_score(
                snapshot
            )

            # Step 2: Calculate lifecycle fit and trust alignment
            lifecycle_fit = self.scorer.calculate_lifecycle_fit(snapshot)
            trust_alignment = self.scorer.calculate_trust_alignment(snapshot)

            # Step 3: Determine risk level
            risk_level = self._determine_risk_level(health_score, trust_alignment)

            # Step 4: Detect anti-patterns
            step_offset = len(scoring_steps)
            antipatterns, detection_steps = self.detector.detect_antipatterns(
                snapshot, step_offset=step_offset
            )

            # Log anti-pattern detections
            for ap in antipatterns:
                self._log_audit(
                    action=AuditAction.ANTIPATTERN_DETECTED,
                    evaluation_id=evaluation_id,
                    game_id=snapshot.game_id,
                    details={
                        "pattern_id": ap.pattern_id,
                        "severity": ap.severity.value,
                    },
                )

            # Step 5: Generate recommendations (triggered by anti-patterns/health)
            step_offset = len(scoring_steps) + len(detection_steps)
            triggered_recommendations, recommendation_steps = self.recommender.generate_recommendations(
                snapshot=snapshot,
                antipatterns=antipatterns,
                health_score=health_score,
                component_scores=component_scores,
                step_offset=step_offset,
            )

            # Step 5b: Generate baseline recommendations (TASK B - always on)
            baseline_recommendations = self.baseline_recommender.generate_baseline_recommendations(
                snapshot=snapshot,
                health_score=health_score,
            )

            # Combine and deduplicate recommendations (triggered first, then baseline)
            # Truncate to MAX_RECOMMENDATIONS (5) to respect schema constraint
            MAX_RECOMMENDATIONS = 5
            seen_ids = set()
            recommendations = []
            for rec in triggered_recommendations + baseline_recommendations:
                if rec.action_id not in seen_ids:
                    seen_ids.add(rec.action_id)
                    recommendations.append(rec)
                    if len(recommendations) >= MAX_RECOMMENDATIONS:
                        break

            # Log recommendation generation
            for rec in recommendations:
                self._log_audit(
                    action=AuditAction.RECOMMENDATION_GENERATED,
                    evaluation_id=evaluation_id,
                    game_id=snapshot.game_id,
                    details={
                        "action_id": rec.action_id,
                        "priority": rec.priority.value,
                        "is_baseline": rec.action_id in [br.action_id for br in baseline_recommendations],
                    },
                )

            # Step 6: Calculate confidence
            confidence = self._calculate_confidence(snapshot, antipatterns)

            # Step 7: Combine explanation traces
            explanation_trace = scoring_steps + detection_steps + recommendation_steps

            # Step 8: Build current posture assessment
            current_posture = CurrentPosture(
                health_score=health_score,
                risk_level=risk_level,
                lifecycle_fit=lifecycle_fit,
                trust_alignment=trust_alignment,
                retention_score=component_scores["retention"].score,
                monetization_score=component_scores["monetization"].score,
                trust_score=component_scores["trust"].score,
                economy_score=component_scores["economy"].score,
            )

            # Step 9: Optional AI narrative (flag-gated, off by default)
            ai_narrative = None
            ai_questions = None
            ai_strategy_narrative = None
            ai_audit_info = None
            ai_status = AIStatus.DISABLED

            # Log evaluation config for debugging (TASK 2)
            logger.info(
                f"Evaluation config: ai_requested={self.enable_ai_narrative}, "
                f"shadow_mode={self.shadow_mode}, snapshot_id={snapshot.snapshot_id}, "
                f"evaluation_id={evaluation_id}"
            )

            if self.enable_ai_narrative:
                # AI was requested - status is at least REQUESTED
                ai_status = AIStatus.REQUESTED

                # Build temporary result for AI adapter (without AI fields)
                temp_result = StrategyRecommendation(
                    evaluation_id=evaluation_id,
                    timestamp=datetime.utcnow(),
                    ruleset_version=self.RULESET_VERSION,
                    game_id=snapshot.game_id,
                    snapshot_id=snapshot.snapshot_id,
                    current_posture=current_posture,
                    detected_antipatterns=antipatterns,
                    recommendations=recommendations,
                    confidence=confidence,
                    explanation_trace=explanation_trace,
                    shadow_mode=self.shadow_mode,
                )

                try:
                    # Try new AI adapter
                    narrative_obj, audit_info = self._generate_ai_narrative_v2(
                        snapshot, temp_result
                    )

                    # Always populate ai_audit_info when AI is requested (TASK 1)
                    ai_audit_info = audit_info.model_dump()

                    if narrative_obj is not None:
                        # AI generation succeeded
                        ai_status = AIStatus.GENERATED
                        ai_strategy_narrative = narrative_obj.model_dump()
                        ai_narrative = narrative_obj.executive_summary
                        ai_questions = narrative_obj.recommended_questions or None

                        self._log_audit(
                            action=AuditAction.AI_NARRATIVE_GENERATED,
                            evaluation_id=evaluation_id,
                            game_id=snapshot.game_id,
                            details={
                                "narrative_length": len(narrative_obj.executive_summary),
                                "evidence_count": len(narrative_obj.evidence_trace),
                                "questions_count": len(narrative_obj.recommended_questions),
                                "ai_status": ai_status.value,
                            },
                            ai_enabled=True,
                            ai_model_id=audit_info.model_id,
                            ai_input_hash=audit_info.input_hash,
                            ai_output_hash=audit_info.output_hash,
                            ai_latency_ms=audit_info.latency_ms,
                            ai_validation_passed=audit_info.validation_passed,
                        )
                    else:
                        # AI generation failed validation
                        # Determine specific failure type
                        if audit_info.blocklist_violations:
                            ai_status = AIStatus.FAILED_VALIDATION
                        elif "grounding" in (audit_info.failure_reason or "").lower():
                            ai_status = AIStatus.FAILED_GROUNDING
                        else:
                            ai_status = AIStatus.FAILED_VALIDATION

                        self._log_audit(
                            action=AuditAction.AI_NARRATIVE_FAILED,
                            evaluation_id=evaluation_id,
                            game_id=snapshot.game_id,
                            details={
                                "failure_reason": audit_info.failure_reason,
                                "ai_status": ai_status.value,
                            },
                            ai_enabled=True,
                            ai_model_id=audit_info.model_id,
                            ai_input_hash=audit_info.input_hash,
                            ai_latency_ms=audit_info.latency_ms,
                            ai_validation_passed=audit_info.validation_passed,
                            ai_blocklist_violations=audit_info.blocklist_violations or None,
                            error=audit_info.failure_reason,
                        )

                        # Fall back to legacy narrative
                        ai_narrative, ai_questions = self._generate_ai_narrative_legacy(
                            snapshot, current_posture, antipatterns, recommendations
                        )

                except Exception as e:
                    # AI generation encountered an error
                    ai_status = AIStatus.ERROR
                    # Still populate audit info with error details
                    ai_audit_info = {
                        "enabled": True,
                        "attempted": True,
                        "succeeded": False,
                        "failure_reason": str(e),
                    }

                    self._log_audit(
                        action=AuditAction.AI_NARRATIVE_FAILED,
                        evaluation_id=evaluation_id,
                        game_id=snapshot.game_id,
                        details={
                            "failure_reason": str(e),
                            "ai_status": ai_status.value,
                            "error_type": type(e).__name__,
                        },
                        ai_enabled=True,
                        error=str(e),
                    )

                    # Fall back to legacy narrative
                    ai_narrative, ai_questions = self._generate_ai_narrative_legacy(
                        snapshot, current_posture, antipatterns, recommendations
                    )

            # Build final recommendation
            result = StrategyRecommendation(
                evaluation_id=evaluation_id,
                timestamp=datetime.utcnow(),
                ruleset_version=self.RULESET_VERSION,
                game_id=snapshot.game_id,
                snapshot_id=snapshot.snapshot_id,
                current_posture=current_posture,
                detected_antipatterns=antipatterns,
                recommendations=recommendations,
                confidence=confidence,
                explanation_trace=explanation_trace,
                ai_status=ai_status,
                ai_narrative=ai_narrative,
                ai_questions=ai_questions,
                ai_strategy_narrative=ai_strategy_narrative,
                ai_audit_info=ai_audit_info,
                shadow_mode=self.shadow_mode,
            )

            # Calculate duration and log completion
            duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
            self._log_audit(
                action=AuditAction.EVALUATION_COMPLETED,
                evaluation_id=evaluation_id,
                game_id=snapshot.game_id,
                details={
                    "health_score": health_score,
                    "antipatterns_found": len(antipatterns),
                    "recommendations_generated": len(recommendations),
                },
                duration_ms=duration_ms,
                inputs_hash=self._hash_snapshot(snapshot),
                outputs_hash=self._hash_result(result),
            )

            return result

        except Exception as e:
            # Log failure
            self._log_audit(
                action=AuditAction.EVALUATION_FAILED,
                evaluation_id=evaluation_id,
                game_id=snapshot.game_id,
                details={"error_type": type(e).__name__},
                error=str(e),
            )
            raise

    def _determine_risk_level(
        self,
        health_score: float,
        trust_alignment: float,
    ) -> RiskLevel:
        """Determine overall risk level."""
        # Combine health and trust alignment
        combined = (health_score * 0.6) + (trust_alignment * 0.4)

        if combined >= 80:
            return RiskLevel.LOW
        elif combined >= 60:
            return RiskLevel.MEDIUM
        elif combined >= 40:
            return RiskLevel.HIGH
        else:
            return RiskLevel.CRITICAL

    def _calculate_confidence(
        self,
        snapshot: StrategySnapshot,
        antipatterns: list,
    ) -> Confidence:
        """Calculate confidence metrics for the evaluation.

        Two-part confidence model:
        - data_completeness: based on fields present
        - decision_confidence: trust in conclusions given lifecycle/signal maturity

        Lifecycle caps (TASK A):
        - soft_launch: cap <= 70
        - growth: cap <= 85
        - maturity: cap <= 95
        - decline: cap <= 85
        """
        # Data completeness: check for optional fields
        total_fields = 13  # Count of main metric fields
        present_fields = total_fields  # All required fields are present by schema

        data_completeness = (present_fields / total_fields) * 100

        # Rule coverage: all rules could be evaluated if data is complete
        rule_coverage = 100.0 if data_completeness == 100 else 90.0

        # Base confidence from data/rules
        base_confidence = (data_completeness * 0.4) + (rule_coverage * 0.6)

        # Reduce for complexity (kept but does NOT increase confidence)
        if len(antipatterns) >= 4:
            base_confidence *= 0.9
        elif len(antipatterns) >= 2:
            base_confidence *= 0.95

        # Apply lifecycle-based cap (TASK A)
        lifecycle_stage = snapshot.lifecycle_stage.value
        lifecycle_caps = {
            "soft_launch": 70,
            "growth": 85,
            "maturity": 95,
            "decline": 85,
        }
        lifecycle_cap = lifecycle_caps.get(lifecycle_stage, 85)

        # Calculate decision_confidence with lifecycle cap
        decision_confidence = min(base_confidence, lifecycle_cap)

        # Apply missing data penalties
        # Note: In our schema, all fields are required, but we check for edge cases
        # In a real implementation, these would be Optional fields
        penalty = 0
        # D30 retention penalty would apply if it were missing
        # Key metric penalties would apply if any were missing

        decision_confidence = max(0, decision_confidence - penalty)

        # Format lifecycle cap message
        lifecycle_cap_applied = f"{lifecycle_stage} cap: {lifecycle_cap}%"

        calibration_note = self._generate_calibration_note(
            data_completeness, rule_coverage, len(antipatterns),
            lifecycle_stage, lifecycle_cap
        )

        return Confidence(
            score=round(decision_confidence, 1),
            calibration_note=calibration_note,
            data_completeness=data_completeness,
            rule_coverage=rule_coverage,
            decision_confidence=round(decision_confidence, 1),
            lifecycle_cap_applied=lifecycle_cap_applied,
        )

    def _generate_calibration_note(
        self,
        data_completeness: float,
        rule_coverage: float,
        antipattern_count: int,
        lifecycle_stage: str,
        lifecycle_cap: int,
    ) -> str:
        """Generate a calibration note explaining confidence."""
        notes = []

        # Lifecycle uncertainty message (TASK A)
        lifecycle_messages = {
            "soft_launch": "Soft launch: results are promising but not yet fully validated",
            "growth": "Growth phase: metrics are stabilizing but patterns may shift",
            "maturity": "Mature phase: metrics are well-established with high confidence",
            "decline": "Decline phase: historical patterns may not predict future performance",
        }
        lifecycle_note = lifecycle_messages.get(
            lifecycle_stage,
            f"{lifecycle_stage}: confidence capped at {lifecycle_cap}%"
        )
        notes.append(lifecycle_note)

        if data_completeness == 100 and rule_coverage == 100:
            notes.append("Full data available")
        elif data_completeness < 100:
            notes.append(f"Data completeness: {data_completeness:.0f}%")

        if antipattern_count >= 4:
            notes.append("Complex situation with multiple issues detected")
        elif antipattern_count >= 2:
            notes.append("Multiple issues detected requiring attention")

        notes.append(f"Evaluated with ruleset v{self.RULESET_VERSION}")

        return ". ".join(notes) + "."

    def _get_ai_adapter(self):
        """Lazy initialization of AI adapter."""
        if self._ai_adapter is None:
            from ..ai_layer.adapter import create_adapter
            self._ai_adapter = create_adapter(
                provider_name=self._ai_provider,
                api_key=self._ai_api_key,
            )
        return self._ai_adapter

    def _generate_ai_narrative_v2(
        self,
        snapshot: StrategySnapshot,
        recommendation: StrategyRecommendation,
    ) -> tuple[Optional[object], AIAuditInfo]:
        """
        Generate AI narrative using the new adapter.

        Returns:
            Tuple of (AIStrategyNarrative or None, AIAuditInfo)
        """
        adapter = self._get_ai_adapter()
        return adapter.generate_narrative(
            snapshot=snapshot,
            recommendation=recommendation,
            ruleset_version=self.RULESET_VERSION,
        )

    def _generate_ai_narrative_legacy(
        self,
        snapshot: StrategySnapshot,
        posture: CurrentPosture,
        antipatterns: list,
        recommendations: list,
    ) -> tuple[Optional[str], Optional[list[str]]]:
        """
        Generate optional AI narrative summary (legacy method).

        IMPORTANT: This is flag-gated and does NOT affect the deterministic
        recommendation output. It is purely for human readability.

        This is the fallback when the new AI adapter fails.
        """
        # Build a simple narrative without AI
        narrative_parts = []

        # Posture summary
        if posture.health_score >= 80:
            health_desc = "healthy"
        elif posture.health_score >= 60:
            health_desc = "moderately healthy"
        elif posture.health_score >= 40:
            health_desc = "concerning"
        else:
            health_desc = "critical"

        narrative_parts.append(
            f"The {snapshot.archetype.value} game '{snapshot.game_id}' in {snapshot.lifecycle_stage.value} "
            f"phase shows {health_desc} strategy health (score: {posture.health_score:.1f}/100)."
        )

        # Anti-pattern summary
        if antipatterns:
            pattern_names = [ap.pattern_name for ap in antipatterns]
            narrative_parts.append(
                f"Detected concerns: {', '.join(pattern_names)}."
            )
        else:
            narrative_parts.append("No significant anti-patterns detected.")

        # Recommendation summary
        if recommendations:
            top_rec = recommendations[0]
            narrative_parts.append(
                f"Top priority action: {top_rec.action}"
            )

        narrative = " ".join(narrative_parts)

        # Generate follow-up questions
        questions = []
        if posture.trust_alignment < 70:
            questions.append("Is the declared trust posture still appropriate for this game?")
        if posture.lifecycle_fit < 70:
            questions.append("Should we reconsider the lifecycle stage classification?")
        if len(antipatterns) > 0:
            questions.append("What resources are available to address the detected anti-patterns?")

        return narrative, questions if questions else None

    def _hash_snapshot(self, snapshot: StrategySnapshot) -> str:
        """Generate a hash of the snapshot for reproducibility verification."""
        data = snapshot.model_dump_json(exclude={"timestamp"})
        return hashlib.sha256(data.encode()).hexdigest()[:16]

    def _hash_result(self, result: StrategyRecommendation) -> str:
        """Generate a hash of the result for integrity verification."""
        # Exclude volatile fields
        data = result.model_dump_json(
            exclude={"timestamp", "evaluation_id", "ai_narrative", "ai_questions"}
        )
        return hashlib.sha256(data.encode()).hexdigest()[:16]

    def _log_audit(
        self,
        action: AuditAction,
        evaluation_id: str,
        game_id: str,
        details: dict,
        duration_ms: Optional[float] = None,
        inputs_hash: Optional[str] = None,
        outputs_hash: Optional[str] = None,
        error: Optional[str] = None,
        ai_enabled: Optional[bool] = None,
        ai_model_id: Optional[str] = None,
        ai_input_hash: Optional[str] = None,
        ai_output_hash: Optional[str] = None,
        ai_latency_ms: Optional[float] = None,
        ai_validation_passed: Optional[bool] = None,
        ai_blocklist_violations: Optional[list[str]] = None,
    ) -> None:
        """Add an entry to the audit log."""
        entry = AuditLogEntry(
            log_id=f"log-{uuid.uuid4().hex[:12]}",
            timestamp=datetime.utcnow(),
            evaluation_id=evaluation_id,
            game_id=game_id,
            action=action,
            component="StrategyEvaluator",
            details=details,
            duration_ms=duration_ms,
            inputs_hash=inputs_hash,
            outputs_hash=outputs_hash,
            ruleset_version=self.RULESET_VERSION,
            shadow_mode=self.shadow_mode,
            error=error,
            ai_enabled=ai_enabled,
            ai_model_id=ai_model_id,
            ai_input_hash=ai_input_hash,
            ai_output_hash=ai_output_hash,
            ai_latency_ms=ai_latency_ms,
            ai_validation_passed=ai_validation_passed,
            ai_blocklist_violations=ai_blocklist_violations,
        )
        self._audit_logs.append(entry)

    def get_audit_logs(self) -> list[AuditLogEntry]:
        """Get all audit logs from this evaluator instance."""
        return self._audit_logs.copy()

    def clear_audit_logs(self) -> None:
        """Clear audit logs (for testing or memory management)."""
        self._audit_logs = []
