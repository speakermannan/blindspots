"""
Shared components for the Blindspots unified suite.
"""

from .theme import inject_theme, THEME
from .components import (
    render_header,
    render_governance_notice,
    render_metric_card,
    render_audit_section,
    render_ai_status_badge,
    render_confidence_indicator,
)

__all__ = [
    "inject_theme",
    "THEME",
    "render_header",
    "render_governance_notice",
    "render_metric_card",
    "render_audit_section",
    "render_ai_status_badge",
    "render_confidence_indicator",
]
