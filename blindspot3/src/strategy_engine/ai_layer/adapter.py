"""
AI Adapter

Provider abstraction for AI narrative generation.
Takes deterministic inputs and returns validated AIStrategyNarrative.
"""

import hashlib
import json
import os
import time
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional

from ..schemas.snapshot import StrategySnapshot
from ..schemas.recommendation import StrategyRecommendation
from ..schemas.ai_narrative import AIStrategyNarrative, AIAuditInfo
from .validators import validate_ai_narrative, DETERMINISTIC_FIELDS


class AIProviderError(Exception):
    """Error from AI provider."""
    pass


class AIProvider(ABC):
    """Abstract base class for AI providers."""

    @property
    @abstractmethod
    def model_id(self) -> str:
        """Return the model identifier."""
        pass

    @abstractmethod
    def generate(self, prompt: str) -> str:
        """
        Generate a response from the AI model.

        Args:
            prompt: The prompt to send to the model

        Returns:
            Raw JSON string response

        Raises:
            AIProviderError: If generation fails
        """
        pass


class OpenAIProvider(AIProvider):
    """OpenAI API provider."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-4-turbo-preview",
    ):
        self._api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self._model = model

        if not self._api_key:
            raise AIProviderError("OpenAI API key not provided")

    @property
    def model_id(self) -> str:
        return f"openai/{self._model}"

    def generate(self, prompt: str) -> str:
        try:
            import openai
            client = openai.OpenAI(api_key=self._api_key)

            response = client.chat.completions.create(
                model=self._model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a strategy analyst assistant. "
                            "You explain deterministic evaluation results. "
                            "You NEVER modify scores or recommendations. "
                            "You ALWAYS return valid JSON matching the requested schema."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.3,  # Lower temperature for more consistent output
            )

            return response.choices[0].message.content

        except ImportError:
            raise AIProviderError("openai package not installed. Run: pip install openai")
        except Exception as e:
            raise AIProviderError(f"OpenAI API error: {str(e)}")


class MockProvider(AIProvider):
    """Mock provider for testing.

    TASK C: Updated to generate lifecycle-aware content with concrete values.
    """

    def __init__(self, response: Optional[dict] = None):
        self._response = response

    @property
    def model_id(self) -> str:
        return "mock/test-model"

    def generate(self, prompt: str) -> str:
        if self._response is None:
            # Parse prompt to extract key values for grounded response
            import re

            # Extract values from prompt (matching the actual prompt format)
            # Health Score: 88.66/100
            health_match = re.search(r"Health Score:\s*(\d+\.?\d*)", prompt)
            health_score = health_match.group(1) if health_match else "unknown"

            # Risk Level: low
            risk_match = re.search(r"Risk Level:\s*(\w+)", prompt)
            risk_level = risk_match.group(1) if risk_match else "unknown"

            # Lifecycle Stage: soft_launch
            lifecycle_match = re.search(r"Lifecycle Stage:\s*(\w+)", prompt)
            lifecycle_stage = lifecycle_match.group(1) if lifecycle_match else "unknown"

            # ARPDAU: $0.08
            arpdau_match = re.search(r"ARPDAU:\s*\$?(\d+\.?\d*)", prompt)
            arpdau = arpdau_match.group(1) if arpdau_match else "unknown"

            # Generate lifecycle-aware executive summary
            if lifecycle_stage == "soft_launch":
                exec_summary = (
                    f"This soft_launch evaluation shows promising early signals with health_score: {health_score} "
                    f"and risk_level: {risk_level}. However, these results are not yet fully validated. "
                    f"The deterministic analysis provides a baseline, but patterns may shift as the game matures."
                )
            elif lifecycle_stage == "decline":
                exec_summary = (
                    f"This decline-phase evaluation shows health_score: {health_score} "
                    f"and risk_level: {risk_level}. Historical patterns may not predict future performance. "
                    f"Focus on protecting loyal players and planning graceful transitions."
                )
            else:
                exec_summary = (
                    f"This evaluation shows health_score: {health_score} and risk_level: {risk_level}. "
                    f"The deterministic analysis identified key areas based on configured thresholds "
                    f"for the {lifecycle_stage} lifecycle stage."
                )

            # Generate lifecycle-aware what_this_means
            if lifecycle_stage == "soft_launch":
                what_means = (
                    f"The strategy engine evaluated your game's monetization posture in soft_launch phase. "
                    f"With health_score: {health_score}, the early indicators are promising but not yet validated. "
                    f"ARPDAU of {arpdau} provides a baseline, but retention cohorts need more time to stabilize. "
                    f"This evaluation establishes monitoring checkpoints rather than definitive assessments."
                )
            else:
                what_means = (
                    f"The strategy engine evaluated your game's monetization posture "
                    f"using deterministic rules. With health_score: {health_score} and risk_level: {risk_level}, "
                    f"each component is scored against archetype-specific thresholds configured in the ruleset. "
                    f"This provides an objective baseline for strategic discussions."
                )

            # Return lifecycle-aware response with concrete values
            return json.dumps({
                "executive_summary": exec_summary,
                "what_this_means": what_means,
                "evidence_trace": [
                    {
                        "field_name": "health_score",
                        "field_value": health_score,
                        "interpretation": f"Overall strategy health indicator at {health_score}/100"
                    },
                    {
                        "field_name": "risk_level",
                        "field_value": risk_level,
                        "interpretation": f"Risk assessment classified as {risk_level}"
                    },
                    {
                        "field_name": "lifecycle_stage",
                        "field_value": lifecycle_stage,
                        "interpretation": f"Game is in {lifecycle_stage} phase, affecting confidence calibration"
                    }
                ],
                "tradeoffs": [],
                "risks": [
                    "Market conditions may affect metric interpretation",
                    "Historical trends not captured in snapshot"
                ],
                "recommended_questions": [
                    "How do these metrics compare to last quarter?",
                    "What external factors might be influencing these results?"
                ],
                "safe_experiments": [],
                "uncertainties": [
                    "Cannot determine causation from correlation in metrics",
                    "Player segment breakdown not available in snapshot"
                ],
                "disclaimer": (
                    "This AI-generated narrative is for explanation purposes only. "
                    "It does not modify the deterministic evaluation results. "
                    "All recommendations require human review and approval."
                ),
            })
        return json.dumps(self._response)


def _build_prompt(
    snapshot: StrategySnapshot,
    recommendation: StrategyRecommendation,
    ruleset_version: str,
) -> str:
    """
    Build the prompt for AI narrative generation.

    The prompt includes:
    - Clear instructions about what AI can/cannot do
    - The deterministic evaluation results
    - The schema the AI must return
    """
    prompt = f"""You are explaining a deterministic monetization strategy evaluation.

CRITICAL RULES:
1. You are EXPLAINING results, not modifying them.
2. You MUST NOT suggest overriding, changing, or bypassing any scores, thresholds, or recommendations.
3. You MUST NOT suggest deploying, writing back, or auto-implementing anything.
4. All claims must be grounded in the provided data. Ungrounded claims go in "uncertainties".
5. Return ONLY valid JSON matching the schema below.

EVALUATION RESULTS TO EXPLAIN:

Game: {snapshot.game_id}
Archetype: {snapshot.archetype.value}
Lifecycle Stage: {snapshot.lifecycle_stage.value}
Trust Posture: {snapshot.trust_posture.value}
Ruleset Version: {ruleset_version}

Health Score: {recommendation.current_posture.health_score}/100
- Retention Score: {recommendation.current_posture.retention_score}/25
- Monetization Score: {recommendation.current_posture.monetization_score}/25
- Trust Score: {recommendation.current_posture.trust_score}/25
- Economy Score: {recommendation.current_posture.economy_score}/25

Risk Level: {recommendation.current_posture.risk_level.value}
Lifecycle Fit: {recommendation.current_posture.lifecycle_fit}%
Trust Alignment: {recommendation.current_posture.trust_alignment}%

Key Metrics:
- ARPDAU: ${snapshot.arpdau:.2f}
- Payer Conversion: {snapshot.payer_conversion_rate}%
- Whale Share: {snapshot.whale_share_pct}%
- D1/D7/D30 Retention: {snapshot.retention.d1}%/{snapshot.retention.d7}%/{snapshot.retention.d30}%
- Refund Rate: {snapshot.refund_rate}%
- Complaint Rate: {snapshot.complaint_rate}%
- Offer Frequency: {snapshot.offer_frequency_daily}/day
- Friction Score: {snapshot.friction_score}/10
- Session Length: {snapshot.avg_session_length_min} min
- Economy Inflation: {snapshot.economy_inflation_index}

Anti-patterns Detected: {len(recommendation.detected_antipatterns)}
{chr(10).join(f"- {ap.pattern_name} ({ap.severity.value})" for ap in recommendation.detected_antipatterns) if recommendation.detected_antipatterns else "None"}

Recommendations: {len(recommendation.recommendations)}
{chr(10).join(f"- [{rec.priority.value.upper()}] {rec.action}" for rec in recommendation.recommendations) if recommendation.recommendations else "None"}

Confidence: {recommendation.confidence.score}%

REQUIRED JSON SCHEMA:
{{
  "executive_summary": "2-3 sentence summary for executives (50-500 chars)",
  "what_this_means": "Plain-language explanation (100-1000 chars)",
  "evidence_trace": [
    {{
      "field_name": "name of deterministic field",
      "field_value": "value from evaluation",
      "interpretation": "what this means"
    }}
  ],
  "tradeoffs": [
    {{
      "action": "action being considered",
      "benefit": "expected benefit",
      "cost": "potential cost",
      "context": "when this matters"
    }}
  ],
  "risks": ["risk 1", "risk 2"],
  "recommended_questions": ["question 1", "question 2"],
  "safe_experiments": [
    {{
      "hypothesis": "what to learn",
      "method": "how to test safely",
      "success_criteria": "how to measure",
      "rollback_plan": "how to undo"
    }}
  ],
  "uncertainties": ["things not grounded in data"],
  "disclaimer": "This AI-generated narrative is for explanation purposes only..."
}}

Return ONLY the JSON object, no markdown or other formatting."""

    return prompt


def _hash_input(prompt: str) -> str:
    """Generate hash of input for audit."""
    return hashlib.sha256(prompt.encode()).hexdigest()[:16]


def _hash_output(response: str) -> str:
    """Generate hash of output for audit."""
    return hashlib.sha256(response.encode()).hexdigest()[:16]


class AIAdapter:
    """
    Adapter for generating AI narratives.

    Handles:
    - Provider abstraction
    - Prompt building
    - Response validation
    - Audit info generation
    """

    def __init__(self, provider: Optional[AIProvider] = None):
        """
        Initialize the adapter.

        Args:
            provider: AI provider to use. If None, uses MockProvider.
        """
        self._provider = provider or MockProvider()

    def generate_narrative(
        self,
        snapshot: StrategySnapshot,
        recommendation: StrategyRecommendation,
        ruleset_version: str,
    ) -> tuple[Optional[AIStrategyNarrative], AIAuditInfo]:
        """
        Generate an AI narrative for the evaluation.

        Args:
            snapshot: The evaluated snapshot
            recommendation: The deterministic recommendation
            ruleset_version: Version of ruleset used

        Returns:
            Tuple of (narrative or None, audit_info)
        """
        audit = AIAuditInfo(
            enabled=True,
            attempted=True,
            model_id=self._provider.model_id,
        )

        start_time = time.time()

        try:
            # Build prompt
            prompt = _build_prompt(snapshot, recommendation, ruleset_version)
            audit.input_hash = _hash_input(prompt)

            # Generate response
            raw_response = self._provider.generate(prompt)
            audit.output_hash = _hash_output(raw_response)

            # Calculate latency
            latency_ms = (time.time() - start_time) * 1000
            audit.latency_ms = latency_ms

            # Parse JSON
            try:
                response_data = json.loads(raw_response)
            except json.JSONDecodeError as e:
                audit.succeeded = False
                audit.failure_reason = f"Invalid JSON response: {str(e)}"
                return None, audit

            # Add metadata
            response_data["model_id"] = self._provider.model_id
            response_data["generation_latency_ms"] = latency_ms
            response_data["generated_at"] = datetime.utcnow().isoformat()

            # Validate with semantic grounding (TASK 4) and lifecycle awareness (TASK C)
            # Extract health_score, risk_level, and lifecycle_stage from the recommendation
            health_score = recommendation.current_posture.health_score
            risk_level = recommendation.current_posture.risk_level.value
            lifecycle_stage = snapshot.lifecycle_stage.value

            narrative, validation_result = validate_ai_narrative(
                response_data,
                available_fields=DETERMINISTIC_FIELDS,
                health_score=health_score,
                risk_level=risk_level,
                lifecycle_stage=lifecycle_stage,
            )

            audit.validation_passed = validation_result.is_valid
            audit.blocklist_violations = validation_result.blocklist_violations

            # Check if it was a grounding failure specifically
            is_grounding_failure = any(
                "grounding violation" in err.lower()
                for err in validation_result.errors
            )

            if validation_result.is_valid and narrative is not None:
                audit.succeeded = True
                return narrative, audit
            else:
                audit.succeeded = False
                failure_reason = "; ".join(
                    validation_result.errors + validation_result.blocklist_violations
                )
                # Mark grounding failures specifically
                if is_grounding_failure:
                    audit.failure_reason = f"Grounding validation failed: {failure_reason}"
                else:
                    audit.failure_reason = failure_reason
                return None, audit

        except AIProviderError as e:
            audit.latency_ms = (time.time() - start_time) * 1000
            audit.succeeded = False
            audit.failure_reason = str(e)
            return None, audit

        except Exception as e:
            audit.latency_ms = (time.time() - start_time) * 1000
            audit.succeeded = False
            audit.failure_reason = f"Unexpected error: {str(e)}"
            return None, audit


def create_adapter(
    provider_name: str = "mock",
    api_key: Optional[str] = None,
    **kwargs,
) -> AIAdapter:
    """
    Factory function to create an AI adapter.

    Args:
        provider_name: Name of provider ("openai" or "mock")
        api_key: API key for the provider
        **kwargs: Additional provider-specific arguments

    Returns:
        Configured AIAdapter
    """
    if provider_name == "openai":
        provider = OpenAIProvider(api_key=api_key, **kwargs)
    elif provider_name == "mock":
        provider = MockProvider(**kwargs)
    else:
        raise ValueError(f"Unknown provider: {provider_name}")

    return AIAdapter(provider=provider)
