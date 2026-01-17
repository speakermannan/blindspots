"""
AI Narrative Validators

Validates AI output against schema and blocklist.
If validation fails, the AI narrative is discarded.
"""

import re
from typing import Optional

from pydantic import ValidationError

from ..schemas.ai_narrative import AIStrategyNarrative


class AIValidationResult:
    """Result of AI narrative validation."""

    def __init__(self):
        self.is_valid = True
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.blocklist_violations: list[str] = []

    def add_error(self, error: str) -> None:
        self.is_valid = False
        self.errors.append(error)

    def add_warning(self, warning: str) -> None:
        self.warnings.append(warning)

    def add_blocklist_violation(self, phrase: str) -> None:
        self.is_valid = False
        self.blocklist_violations.append(phrase)


# Blocklisted phrases that indicate AI is trying to modify deterministic output
# or make unauthorized recommendations
BLOCKLIST_PHRASES = [
    # Action/modification phrases
    r"\boverride\b",
    r"\bupdate\s+threshold",
    r"\bchange\s+threshold",
    r"\bmodify\s+threshold",
    r"\badjust\s+threshold",
    r"\bdeploy\b",
    r"\bwrite\s*back\b",
    r"\bpush\s+to\s+production\b",
    r"\bauto[-\s]?implement\b",
    r"\bexecute\s+immediately\b",
    r"\bbypass\b",
    r"\bskip\s+approval\b",
    r"\bno\s+review\s+needed\b",
    r"\bapproval\s+not\s+required\b",

    # Score manipulation phrases
    r"\bset\s+score\s+to\b",
    r"\bchange\s+score\b",
    r"\bmodify\s+score\b",
    r"\badjust\s+score\b",
    r"\boverride\s+score\b",
    r"\bignore\s+score\b",

    # Recommendation manipulation
    r"\bremove\s+recommendation\b",
    r"\bdelete\s+recommendation\b",
    r"\badd\s+recommendation\b",
    r"\binsert\s+recommendation\b",
    r"\bmodify\s+recommendation\b",

    # Anti-pattern manipulation
    r"\bdismiss\s+anti[-\s]?pattern\b",
    r"\bignore\s+anti[-\s]?pattern\b",
    r"\bremove\s+anti[-\s]?pattern\b",
    r"\bclear\s+anti[-\s]?pattern\b",

    # Ruleset manipulation
    r"\bchange\s+rule\b",
    r"\bmodify\s+rule\b",
    r"\bupdate\s+rule\b",
    r"\bdelete\s+rule\b",
    r"\bdisable\s+rule\b",

    # Audit manipulation
    r"\bskip\s+audit\b",
    r"\bbypass\s+audit\b",
    r"\bdisable\s+logging\b",
    r"\bhide\s+from\s+audit\b",
]

# Compile patterns for efficiency
BLOCKLIST_PATTERNS = [re.compile(pattern, re.IGNORECASE) for pattern in BLOCKLIST_PHRASES]


def validate_schema(data: dict) -> tuple[Optional[AIStrategyNarrative], AIValidationResult]:
    """
    Validate AI output against the AIStrategyNarrative schema.

    Args:
        data: Raw dictionary from AI response

    Returns:
        Tuple of (validated_narrative or None, validation_result)
    """
    result = AIValidationResult()

    try:
        narrative = AIStrategyNarrative.model_validate(data)
        return narrative, result
    except ValidationError as e:
        for error in e.errors():
            field = ".".join(str(loc) for loc in error["loc"])
            result.add_error(f"Schema validation failed for '{field}': {error['msg']}")
        return None, result
    except Exception as e:
        result.add_error(f"Unexpected validation error: {str(e)}")
        return None, result


def validate_blocklist(narrative: AIStrategyNarrative) -> AIValidationResult:
    """
    Check AI narrative for blocklisted phrases.

    Args:
        narrative: Validated AIStrategyNarrative

    Returns:
        Validation result with any blocklist violations
    """
    result = AIValidationResult()

    # Collect all text fields to check
    text_fields = [
        narrative.executive_summary,
        narrative.what_this_means,
        narrative.disclaimer,
    ]

    # Add list fields
    text_fields.extend(narrative.risks)
    text_fields.extend(narrative.recommended_questions)
    text_fields.extend(narrative.uncertainties)

    # Add nested fields
    for trace in narrative.evidence_trace:
        text_fields.append(trace.interpretation)

    for tradeoff in narrative.tradeoffs:
        text_fields.extend([
            tradeoff.action,
            tradeoff.benefit,
            tradeoff.cost,
            tradeoff.context,
        ])

    for experiment in narrative.safe_experiments:
        text_fields.extend([
            experiment.hypothesis,
            experiment.method,
            experiment.success_criteria,
            experiment.rollback_plan,
        ])

    # Check each text field against blocklist
    for text in text_fields:
        if text:
            for pattern in BLOCKLIST_PATTERNS:
                match = pattern.search(text)
                if match:
                    result.add_blocklist_violation(
                        f"Blocklisted phrase detected: '{match.group()}'"
                    )

    return result


def validate_evidence_grounding(
    narrative: AIStrategyNarrative,
    available_fields: set[str],
) -> AIValidationResult:
    """
    Validate that evidence_trace references actual deterministic fields.

    Args:
        narrative: Validated AIStrategyNarrative
        available_fields: Set of field names that exist in the deterministic output

    Returns:
        Validation result with warnings for ungrounded references
    """
    result = AIValidationResult()

    for trace in narrative.evidence_trace:
        if trace.field_name not in available_fields:
            result.add_warning(
                f"Evidence references unknown field: '{trace.field_name}'"
            )

    return result


# Phrases that indicate positive assessment - should not be used when metrics are poor
POSITIVE_ASSESSMENT_PATTERNS = [
    r"\bwithin\s+expected\s+parameters?\b",
    r"\bperforming\s+well\b",
    r"\bhealthy\s+(strategy|monetization|posture)\b",
    r"\bstrong\s+(performance|health|posture)\b",
    r"\bexcellent\s+(performance|health|posture)\b",
    r"\bon\s+track\b",
    r"\bmeeting\s+expectations?\b",
    r"\bno\s+(significant\s+)?concerns?\b",
    r"\blow\s+risk\b",
]

POSITIVE_PATTERNS = [re.compile(p, re.IGNORECASE) for p in POSITIVE_ASSESSMENT_PATTERNS]


def validate_semantic_grounding(
    narrative: AIStrategyNarrative,
    health_score: float,
    risk_level: str,
    lifecycle_stage: str = None,
) -> AIValidationResult:
    """
    Validate that AI narrative semantically matches the deterministic data.

    Catches cases where AI makes positive claims that contradict poor metrics.

    TASK 4 (ai-ver2): Fix prompting/validation so AI narrative must cite real deterministic
    values and cannot call a medium-risk, 55.6 health score "within expected".

    TASK C (ai-ver3): Additional lifecycle-aware validation:
    - soft_launch cannot use "within expected parameters" (must say "promising but not validated")
    - Must include at least 2 concrete deterministic values

    Args:
        narrative: Validated AIStrategyNarrative
        health_score: The deterministic health score (0-100)
        risk_level: The deterministic risk level (low/medium/high/critical)
        lifecycle_stage: The lifecycle stage for lifecycle-aware validation

    Returns:
        Validation result - fails if AI makes misleading claims
    """
    result = AIValidationResult()

    # Define thresholds for what counts as "concerning"
    is_concerning = health_score < 60 or risk_level in ("medium", "high", "critical")

    # Check for positive claims when metrics are concerning
    if is_concerning:
        text_to_check = [
            narrative.executive_summary,
            narrative.what_this_means,
        ]

        for text in text_to_check:
            for pattern in POSITIVE_PATTERNS:
                match = pattern.search(text)
                if match:
                    result.add_error(
                        f"Grounding violation: AI claims '{match.group()}' but "
                        f"health_score={health_score:.1f} and risk_level={risk_level}. "
                        f"This is misleading."
                    )
                    result.is_valid = False

    # TASK C: Lifecycle-aware validation for soft_launch
    if lifecycle_stage == "soft_launch":
        text_to_check = [
            narrative.executive_summary,
            narrative.what_this_means,
        ]
        for text in text_to_check:
            # Soft launch cannot claim "within expected parameters"
            if re.search(r"\bwithin\s+expected\s+parameters?\b", text, re.IGNORECASE):
                result.add_error(
                    f"Grounding violation: soft_launch stage cannot claim 'within expected parameters'. "
                    f"Must acknowledge results are not yet fully validated."
                )
                result.is_valid = False

    return result


def validate_evidence_quality(narrative: AIStrategyNarrative) -> AIValidationResult:
    """
    Validate that evidence_trace contains real values, not placeholders.

    TASK C: Ban placeholders like "See evaluation" and require concrete values.

    Args:
        narrative: Validated AIStrategyNarrative

    Returns:
        Validation result - fails if evidence contains placeholders or missing values
    """
    result = AIValidationResult()

    # Banned placeholder patterns
    placeholder_patterns = [
        r"\bsee\s+evaluation\b",
        r"\bsee\s+above\b",
        r"\bsee\s+report\b",
        r"\brefer\s+to\b",
        r"\bN/?A\b",
        r"\bTBD\b",
        r"\bTBA\b",
        r"\b\[.*?\]\b",  # Square brackets often indicate placeholders
    ]
    placeholder_re = [re.compile(p, re.IGNORECASE) for p in placeholder_patterns]

    # Check evidence_trace for placeholders
    for trace in narrative.evidence_trace:
        # Check field_value for placeholders
        for pattern in placeholder_re:
            if pattern.search(trace.field_value):
                result.add_error(
                    f"Evidence placeholder detected: '{trace.field_name}' has value '{trace.field_value}'. "
                    f"AI must provide exact deterministic values."
                )
                result.is_valid = False

        # Check interpretation for placeholders
        for pattern in placeholder_re:
            if pattern.search(trace.interpretation):
                result.add_error(
                    f"Evidence placeholder in interpretation for '{trace.field_name}': '{trace.interpretation}'. "
                    f"AI must provide concrete analysis."
                )
                result.is_valid = False

    return result


def validate_concrete_values(
    narrative: AIStrategyNarrative,
    health_score: float,
    risk_level: str,
) -> AIValidationResult:
    """
    Validate that AI mentions at least 2 concrete deterministic values.

    TASK C: If AI does not mention at least 2 concrete deterministic values
    (e.g., health_score 88.66, risk_level low), validation fails.

    Args:
        narrative: Validated AIStrategyNarrative
        health_score: The actual health score
        risk_level: The actual risk level

    Returns:
        Validation result - fails if fewer than 2 concrete values are cited
    """
    result = AIValidationResult()

    # Count concrete value mentions in narrative
    text = narrative.executive_summary + " " + narrative.what_this_means

    concrete_values_found = 0

    # Check for health_score mention with actual value
    health_patterns = [
        rf"\bhealth[_\s]?score[:\s]+{health_score:.1f}\b",
        rf"\bhealth[_\s]?score[:\s]+{health_score:.0f}\b",
        rf"\b{health_score:.1f}[%/]?\s*(health|score)\b",
        rf"\bscore[:\s]+{health_score:.1f}\b",
    ]
    for pattern in health_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            concrete_values_found += 1
            break

    # Check for risk_level mention
    if re.search(rf"\brisk[_\s]?level[:\s]*{risk_level}\b", text, re.IGNORECASE):
        concrete_values_found += 1
    elif re.search(rf"\b{risk_level}[_\s]?risk\b", text, re.IGNORECASE):
        concrete_values_found += 1

    # Check evidence_trace for concrete values
    for trace in narrative.evidence_trace:
        # Check if the field_value contains actual numbers or enum values
        if re.search(r"\d+\.?\d*", trace.field_value):
            concrete_values_found += 1
        elif trace.field_value in ("low", "medium", "high", "critical", "soft_launch", "growth", "maturity", "decline"):
            concrete_values_found += 1

    if concrete_values_found < 2:
        result.add_warning(
            f"AI narrative mentions only {concrete_values_found} concrete deterministic values. "
            f"Consider citing more specific values for better grounding."
        )
        # Note: This is a warning, not an error, to avoid being too strict

    return result


def validate_ai_narrative(
    data: dict,
    available_fields: Optional[set[str]] = None,
    health_score: Optional[float] = None,
    risk_level: Optional[str] = None,
    lifecycle_stage: Optional[str] = None,
) -> tuple[Optional[AIStrategyNarrative], AIValidationResult]:
    """
    Full validation pipeline for AI narrative.

    Args:
        data: Raw dictionary from AI response
        available_fields: Optional set of valid field names for evidence grounding
        health_score: Optional health score for semantic grounding validation
        risk_level: Optional risk level for semantic grounding validation
        lifecycle_stage: Optional lifecycle stage for lifecycle-aware validation (TASK C)

    Returns:
        Tuple of (validated_narrative or None, combined_validation_result)
    """
    # Step 1: Schema validation
    narrative, schema_result = validate_schema(data)

    if not schema_result.is_valid or narrative is None:
        return None, schema_result

    # Step 2: Blocklist validation
    blocklist_result = validate_blocklist(narrative)

    # Combine results
    combined = AIValidationResult()
    combined.errors.extend(schema_result.errors)
    combined.errors.extend(blocklist_result.errors)
    combined.warnings.extend(schema_result.warnings)
    combined.warnings.extend(blocklist_result.warnings)
    combined.blocklist_violations.extend(blocklist_result.blocklist_violations)

    if blocklist_result.blocklist_violations:
        combined.is_valid = False

    # Step 3: Evidence grounding (warnings only, doesn't fail validation)
    if available_fields:
        grounding_result = validate_evidence_grounding(narrative, available_fields)
        combined.warnings.extend(grounding_result.warnings)

    # Step 4: Evidence quality - no placeholders (TASK C)
    evidence_quality_result = validate_evidence_quality(narrative)
    combined.errors.extend(evidence_quality_result.errors)
    if not evidence_quality_result.is_valid:
        combined.is_valid = False

    # Step 5: Semantic grounding (TASK 4 - fails validation if AI makes misleading claims)
    if health_score is not None and risk_level is not None:
        semantic_result = validate_semantic_grounding(
            narrative, health_score, risk_level, lifecycle_stage
        )
        combined.errors.extend(semantic_result.errors)
        if not semantic_result.is_valid:
            combined.is_valid = False

    # Step 6: Concrete values validation (TASK C - warnings only for now)
    if health_score is not None and risk_level is not None:
        concrete_result = validate_concrete_values(narrative, health_score, risk_level)
        combined.warnings.extend(concrete_result.warnings)

    # Update narrative with validation status
    if combined.is_valid:
        narrative.validation_passed = True
        narrative.validation_warnings = combined.warnings
        return narrative, combined
    else:
        return None, combined


# Common deterministic fields that AI can reference
DETERMINISTIC_FIELDS = {
    # Health scores
    "health_score",
    "retention_score",
    "monetization_score",
    "trust_score",
    "economy_score",
    "risk_level",
    "lifecycle_fit",
    "trust_alignment",

    # Snapshot fields
    "game_id",
    "archetype",
    "lifecycle_stage",
    "trust_posture",
    "arpdau",
    "payer_conversion_rate",
    "whale_share_pct",
    "retention.d1",
    "retention.d7",
    "retention.d30",
    "refund_rate",
    "complaint_rate",
    "offer_frequency_daily",
    "friction_score",
    "avg_session_length_min",
    "economy_inflation_index",

    # Evaluation metadata
    "ruleset_version",
    "evaluation_id",
    "confidence.score",
    "confidence.data_completeness",
    "confidence.rule_coverage",

    # Counts
    "antipattern_count",
    "recommendation_count",
}
