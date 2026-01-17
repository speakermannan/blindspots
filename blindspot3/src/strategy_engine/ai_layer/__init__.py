"""Optional AI layer for narrative generation (flag-gated)."""

from .summarizer import AINarrativeSummarizer
from .adapter import AIAdapter, AIProvider, MockProvider, OpenAIProvider, create_adapter
from .validators import (
    validate_ai_narrative,
    validate_schema,
    validate_blocklist,
    AIValidationResult,
    BLOCKLIST_PHRASES,
    DETERMINISTIC_FIELDS,
)

__all__ = [
    "AINarrativeSummarizer",
    "AIAdapter",
    "AIProvider",
    "MockProvider",
    "OpenAIProvider",
    "create_adapter",
    "validate_ai_narrative",
    "validate_schema",
    "validate_blocklist",
    "AIValidationResult",
    "BLOCKLIST_PHRASES",
    "DETERMINISTIC_FIELDS",
]
