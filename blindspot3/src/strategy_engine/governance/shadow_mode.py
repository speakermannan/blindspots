"""
Shadow Mode Runner

Enables simulation/testing of strategy evaluations without any side effects.
Shadow mode is critical for safe testing of rule changes and new snapshots.
"""

from datetime import datetime
from typing import Optional

from ..schemas.snapshot import StrategySnapshot
from ..schemas.recommendation import StrategyRecommendation
from ..engine.evaluator import StrategyEvaluator


class ShadowModeRunner:
    """
    Runs strategy evaluations in shadow mode.

    Shadow mode:
    - Marks all outputs as simulation-only
    - Enables side-by-side comparison with production rules
    - Supports A/B testing of rule changes
    - Never affects production systems

    This is essential for governance: any rule changes should be
    tested in shadow mode before deployment.
    """

    def __init__(
        self,
        enable_ai_narrative: bool = False,
        ai_provider: Optional[str] = None,
        ai_api_key: Optional[str] = None,
    ):
        """
        Initialize the shadow mode runner.

        Args:
            enable_ai_narrative: Whether to enable AI narrative in shadow mode
            ai_provider: AI provider name (e.g., "mock", "openai")
            ai_api_key: API key for the AI provider
        """
        self.evaluator = StrategyEvaluator(
            shadow_mode=True,
            enable_ai_narrative=enable_ai_narrative,
            ai_provider=ai_provider,
            ai_api_key=ai_api_key,
        )

    def evaluate(self, snapshot: StrategySnapshot) -> StrategyRecommendation:
        """
        Evaluate a snapshot in shadow mode.

        The result is identical to production evaluation but marked
        as shadow_mode=True.

        Args:
            snapshot: The strategy snapshot to evaluate

        Returns:
            StrategyRecommendation marked as shadow mode
        """
        return self.evaluator.evaluate(snapshot)

    def compare_with_production(
        self,
        snapshot: StrategySnapshot,
        production_evaluator: Optional[StrategyEvaluator] = None,
    ) -> dict:
        """
        Compare shadow mode evaluation with production.

        Useful for testing rule changes before deployment.

        Args:
            snapshot: The strategy snapshot to evaluate
            production_evaluator: Production evaluator instance

        Returns:
            Comparison results
        """
        if production_evaluator is None:
            production_evaluator = StrategyEvaluator(
                shadow_mode=False,
                enable_ai_narrative=False,
            )

        # Run both evaluations
        shadow_result = self.evaluate(snapshot)
        production_result = production_evaluator.evaluate(snapshot)

        # Compare results
        comparison = {
            "snapshot_id": snapshot.snapshot_id,
            "game_id": snapshot.game_id,
            "timestamp": datetime.utcnow().isoformat(),
            "shadow_ruleset_version": shadow_result.ruleset_version,
            "production_ruleset_version": production_result.ruleset_version,
            "health_score": {
                "shadow": shadow_result.current_posture.health_score,
                "production": production_result.current_posture.health_score,
                "difference": (
                    shadow_result.current_posture.health_score
                    - production_result.current_posture.health_score
                ),
            },
            "risk_level": {
                "shadow": shadow_result.current_posture.risk_level.value,
                "production": production_result.current_posture.risk_level.value,
                "changed": (
                    shadow_result.current_posture.risk_level
                    != production_result.current_posture.risk_level
                ),
            },
            "antipatterns": {
                "shadow": [ap.pattern_id for ap in shadow_result.detected_antipatterns],
                "production": [ap.pattern_id for ap in production_result.detected_antipatterns],
                "added": list(
                    set(ap.pattern_id for ap in shadow_result.detected_antipatterns)
                    - set(ap.pattern_id for ap in production_result.detected_antipatterns)
                ),
                "removed": list(
                    set(ap.pattern_id for ap in production_result.detected_antipatterns)
                    - set(ap.pattern_id for ap in shadow_result.detected_antipatterns)
                ),
            },
            "recommendations": {
                "shadow": [rec.action_id for rec in shadow_result.recommendations],
                "production": [rec.action_id for rec in production_result.recommendations],
                "added": list(
                    set(rec.action_id for rec in shadow_result.recommendations)
                    - set(rec.action_id for rec in production_result.recommendations)
                ),
                "removed": list(
                    set(rec.action_id for rec in production_result.recommendations)
                    - set(rec.action_id for rec in shadow_result.recommendations)
                ),
            },
        }

        return comparison

    def batch_shadow_test(
        self,
        snapshots: list[StrategySnapshot],
    ) -> dict:
        """
        Run shadow mode evaluation on multiple snapshots.

        Useful for regression testing rule changes.

        Args:
            snapshots: List of strategy snapshots to test

        Returns:
            Batch test results with statistics
        """
        results = []
        health_scores = []
        antipattern_counts = []
        recommendation_counts = []

        for snapshot in snapshots:
            result = self.evaluate(snapshot)
            results.append(
                {
                    "game_id": snapshot.game_id,
                    "snapshot_id": snapshot.snapshot_id,
                    "health_score": result.current_posture.health_score,
                    "risk_level": result.current_posture.risk_level.value,
                    "antipattern_count": len(result.detected_antipatterns),
                    "antipatterns": [ap.pattern_id for ap in result.detected_antipatterns],
                    "recommendation_count": len(result.recommendations),
                }
            )
            health_scores.append(result.current_posture.health_score)
            antipattern_counts.append(len(result.detected_antipatterns))
            recommendation_counts.append(len(result.recommendations))

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "ruleset_version": self.evaluator.RULESET_VERSION,
            "shadow_mode": True,
            "total_snapshots": len(snapshots),
            "statistics": {
                "health_score": {
                    "min": min(health_scores) if health_scores else None,
                    "max": max(health_scores) if health_scores else None,
                    "average": (
                        sum(health_scores) / len(health_scores) if health_scores else None
                    ),
                },
                "antipatterns": {
                    "total_detected": sum(antipattern_counts),
                    "average_per_snapshot": (
                        sum(antipattern_counts) / len(antipattern_counts)
                        if antipattern_counts
                        else None
                    ),
                },
                "recommendations": {
                    "total_generated": sum(recommendation_counts),
                    "average_per_snapshot": (
                        sum(recommendation_counts) / len(recommendation_counts)
                        if recommendation_counts
                        else None
                    ),
                },
            },
            "results": results,
        }

    def validate_determinism(
        self,
        snapshot: StrategySnapshot,
        iterations: int = 5,
    ) -> dict:
        """
        Validate that evaluation is deterministic.

        Runs the same snapshot multiple times and verifies identical results.

        Args:
            snapshot: The strategy snapshot to test
            iterations: Number of times to run the evaluation

        Returns:
            Validation results
        """
        results = []

        for i in range(iterations):
            result = self.evaluate(snapshot)
            results.append(
                {
                    "iteration": i + 1,
                    "evaluation_id": result.evaluation_id,
                    "health_score": result.current_posture.health_score,
                    "risk_level": result.current_posture.risk_level.value,
                    "antipatterns": sorted([ap.pattern_id for ap in result.detected_antipatterns]),
                    "recommendations": sorted([rec.action_id for rec in result.recommendations]),
                }
            )

        # Check determinism
        is_deterministic = True
        reference = results[0]

        for result in results[1:]:
            if result["health_score"] != reference["health_score"]:
                is_deterministic = False
            if result["risk_level"] != reference["risk_level"]:
                is_deterministic = False
            if result["antipatterns"] != reference["antipatterns"]:
                is_deterministic = False
            if result["recommendations"] != reference["recommendations"]:
                is_deterministic = False

        return {
            "snapshot_id": snapshot.snapshot_id,
            "game_id": snapshot.game_id,
            "iterations": iterations,
            "is_deterministic": is_deterministic,
            "results": results,
        }
