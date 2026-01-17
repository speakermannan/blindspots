"""
Shared UI Components for Blindspots Suite

Reusable components that maintain consistent styling across all modules.
"""

import streamlit as st
from datetime import datetime
from typing import Optional, Dict, Any, List


def render_header(title: str, subtitle: str, icon: str = ""):
    """Render a consistent page header."""
    st.markdown(f"""
    <div style="margin-bottom: 1.5rem;">
        <h1 style="margin-bottom: 0.5rem;">{icon} {title}</h1>
        <p style="color: var(--text-secondary); font-size: 1rem; margin: 0;">
            {subtitle}
        </p>
    </div>
    """, unsafe_allow_html=True)


def render_governance_notice(custom_text: Optional[str] = None):
    """Render the governance notice banner."""
    default_text = """
    All outputs are <strong>deterministic</strong> and <strong>auditable</strong>.
    Recommendations require human approval before implementation.
    No automatic write-back to production systems.
    """
    text = custom_text if custom_text else default_text

    st.markdown(f"""
    <div class="governance-notice">
        <div class="governance-notice-title">
            Governance Notice
        </div>
        <p class="governance-notice-content">{text}</p>
    </div>
    """, unsafe_allow_html=True)


def render_metric_card(
    label: str,
    value: str,
    delta: Optional[str] = None,
    delta_color: str = "normal"
):
    """Render a styled metric card."""
    delta_html = ""
    if delta:
        color_map = {
            "good": "var(--accent-green)",
            "bad": "var(--accent-red)",
            "normal": "var(--text-muted)"
        }
        color = color_map.get(delta_color, "var(--text-muted)")
        delta_html = f'<div style="color: {color}; font-size: 0.875rem; margin-top: 0.25rem;">{delta}</div>'

    st.markdown(f"""
    <div class="metric-card">
        <div style="color: var(--text-muted); font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.05em;">
            {label}
        </div>
        <div style="color: var(--text-primary); font-size: 1.5rem; font-weight: 600; margin-top: 0.25rem;">
            {value}
        </div>
        {delta_html}
    </div>
    """, unsafe_allow_html=True)


def render_audit_section(
    evaluation_id: str,
    ruleset_version: str,
    timestamp: Optional[datetime] = None,
    additional_info: Optional[Dict[str, str]] = None
):
    """Render the audit information section."""
    ts = timestamp or datetime.utcnow()
    ts_str = ts.strftime("%Y-%m-%d %H:%M:%S UTC")

    additional_html = ""
    if additional_info:
        for key, value in additional_info.items():
            additional_html += f"""
            <div style="display: flex; justify-content: space-between; margin-top: 0.5rem;">
                <span style="color: var(--text-muted);">{key}</span>
                <code>{value}</code>
            </div>
            """

    with st.expander("Audit Trail", expanded=False):
        st.markdown(f"""
        <div class="audit-section">
            <div style="display: flex; justify-content: space-between;">
                <span style="color: var(--text-muted);">Evaluation ID</span>
                <code>{evaluation_id}</code>
            </div>
            <div style="display: flex; justify-content: space-between; margin-top: 0.5rem;">
                <span style="color: var(--text-muted);">Ruleset Version</span>
                <code>{ruleset_version}</code>
            </div>
            <div style="display: flex; justify-content: space-between; margin-top: 0.5rem;">
                <span style="color: var(--text-muted);">Timestamp</span>
                <code>{ts_str}</code>
            </div>
            {additional_html}
        </div>
        """, unsafe_allow_html=True)


def render_ai_status_badge(status: str):
    """
    Render the AI status badge.

    Args:
        status: One of "disabled", "generated", "failed_validation", "pending"
    """
    status_config = {
        "disabled": {
            "class": "status-disabled",
            "icon": "",
            "text": "AI Disabled"
        },
        "generated": {
            "class": "status-enabled",
            "icon": "",
            "text": "AI Generated"
        },
        "failed_validation": {
            "class": "status-error",
            "icon": "",
            "text": "Validation Failed"
        },
        "pending": {
            "class": "status-warning",
            "icon": "",
            "text": "Pending"
        }
    }

    config = status_config.get(status, status_config["disabled"])

    st.markdown(f"""
    <span class="status-badge {config['class']}">
        {config['icon']} {config['text']}
    </span>
    """, unsafe_allow_html=True)


def render_confidence_indicator(
    label: str,
    confidence: float,
    data_completeness: Optional[float] = None
):
    """
    Render a confidence bar indicator.

    Args:
        label: Label for the indicator
        confidence: Value between 0 and 1
        data_completeness: Optional data completeness value (0-1)
    """
    pct = int(confidence * 100)

    if confidence >= 0.8:
        level_class = "confidence-high"
        level_text = "High"
    elif confidence >= 0.5:
        level_class = "confidence-medium"
        level_text = "Medium"
    else:
        level_class = "confidence-low"
        level_text = "Low"

    completeness_html = ""
    if data_completeness is not None:
        comp_pct = int(data_completeness * 100)
        completeness_html = f"""
        <div style="margin-top: 0.5rem;">
            <div style="display: flex; justify-content: space-between; font-size: 0.75rem;">
                <span style="color: var(--text-muted);">Data Completeness</span>
                <span style="color: var(--text-secondary);">{comp_pct}%</span>
            </div>
            <div class="confidence-bar">
                <div class="confidence-fill" style="width: {comp_pct}%; background-color: var(--accent-blue);"></div>
            </div>
        </div>
        """

    st.markdown(f"""
    <div class="metric-card">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <span style="color: var(--text-muted); font-size: 0.75rem; text-transform: uppercase;">
                {label}
            </span>
            <span class="risk-{level_text.lower()}">{level_text} ({pct}%)</span>
        </div>
        <div class="confidence-bar" style="margin-top: 0.5rem;">
            <div class="confidence-fill {level_class}" style="width: {pct}%;"></div>
        </div>
        {completeness_html}
    </div>
    """, unsafe_allow_html=True)


def render_ai_narrative(narrative: str, citations: Optional[List[str]] = None):
    """
    Render an AI-generated narrative with proper labeling.

    Args:
        narrative: The AI-generated text
        citations: Optional list of metric citations
    """
    citations_html = ""
    if citations:
        citations_list = ", ".join([f"<code>{c}</code>" for c in citations])
        citations_html = f"""
        <div style="margin-top: 0.75rem; font-size: 0.75rem; color: var(--text-muted);">
            Based on: {citations_list}
        </div>
        """

    st.markdown(f"""
    <div class="ai-narrative">
        <div class="ai-narrative-label">
            AI Explanation Only - Not a Recommendation
        </div>
        <div class="ai-narrative-content">
            {narrative}
        </div>
        {citations_html}
    </div>
    """, unsafe_allow_html=True)


def render_section_header(title: str):
    """Render a styled section header."""
    st.markdown(f"""
    <div class="section-label">{title}</div>
    """, unsafe_allow_html=True)


def render_risk_badge(risk_level: str):
    """
    Render a risk level badge.

    Args:
        risk_level: One of "low", "medium", "high", "critical"
    """
    st.markdown(f"""
    <span class="risk-{risk_level.lower()}">{risk_level.upper()}</span>
    """, unsafe_allow_html=True)


def render_sample_data_card(
    title: str,
    description: str,
    metadata: Dict[str, str],
    selected: bool = False
) -> bool:
    """
    Render a clickable sample data card.

    Returns True if the card is selected.
    """
    selected_class = "sample-card-selected" if selected else ""

    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown(f"""
        <div class="sample-card {selected_class}">
            <div style="font-weight: 600; color: var(--text-primary); margin-bottom: 0.25rem;">
                {title}
            </div>
            <div style="font-size: 0.875rem; color: var(--text-secondary); margin-bottom: 0.5rem;">
                {description}
            </div>
            <div style="font-size: 0.75rem; color: var(--text-muted);">
                {' | '.join([f"{k}: {v}" for k, v in metadata.items()])}
            </div>
        </div>
        """, unsafe_allow_html=True)

    return selected


def render_output_viewer(
    deterministic_output: Any,
    ai_narrative: Optional[str] = None,
    ai_status: str = "disabled"
):
    """
    Render the standardized output viewer.

    Shows deterministic output first, then optional AI narrative with clear labeling.
    """
    # Deterministic output
    render_section_header("Deterministic Output")
    if isinstance(deterministic_output, dict):
        st.json(deterministic_output)
    elif isinstance(deterministic_output, str):
        st.code(deterministic_output, language="json")
    else:
        st.write(deterministic_output)

    # AI narrative (if enabled and available)
    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    if ai_status != "disabled" and ai_narrative:
        render_ai_narrative(ai_narrative)
    else:
        st.markdown("""
        <div style="color: var(--text-muted); font-size: 0.875rem; font-style: italic;">
            AI narrative not generated. Enable AI layer to see explanatory narrative.
        </div>
        """, unsafe_allow_html=True)
