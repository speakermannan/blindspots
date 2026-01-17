"""
Blind Spot 3 - Strategy Review UI

A minimal Streamlit interface for strategy evaluation.
This is NOT a dashboard (that's Blind Spot 2).
This is a strategy review screen for evaluating monetization posture.
"""

import json
import os
import sys
from pathlib import Path

import streamlit as st

# Add src to path for imports (works both standalone and as module)
_bs3_root = Path(__file__).parent
if str(_bs3_root / "src") not in sys.path:
    sys.path.insert(0, str(_bs3_root / "src"))

from strategy_engine.schemas.snapshot import (
    GameArchetype,
    LifecycleStage,
    RetentionMetrics,
    StrategySnapshot,
    TrustPosture,
)
from strategy_engine.engine.evaluator import StrategyEvaluator
from strategy_engine.governance.shadow_mode import ShadowModeRunner
from strategy_engine.ai_layer.summarizer import AINarrativeSummarizer


# Flag to control standalone vs embedded mode
_STANDALONE = __name__ == "__main__"

# Page config - only when running standalone
if _STANDALONE:
    st.set_page_config(
        page_title="Blind Spot 3 - Strategy Review",
        page_icon="",
        layout="wide",
    )

# Custom CSS with Design Tokens for Dark Theme
# WCAG AA compliant contrast ratios (4.5:1 for normal text, 3:1 for large text)
# Only inject when running standalone (unified app has shared theme)
if _STANDALONE:
    st.markdown("""
<style>
    /* ========================================
       DESIGN TOKENS - Dark Theme
       ======================================== */
    :root {
        /* Background Surfaces */
        --surface-base: #0e1117;
        --surface-elevated: #1a1d24;
        --surface-card: #21262d;
        --surface-hover: #2d333b;

        /* Text Colors - WCAG AA compliant on dark backgrounds */
        --text-primary: #f0f2f5;      /* High contrast: ~15:1 on base */
        --text-secondary: #9ca3af;    /* Muted: ~7:1 on base */
        --text-tertiary: #6b7280;     /* Subtle: ~4.5:1 on base */

        /* Accent Colors */
        --accent-blue: #60a5fa;       /* Info/Governance */
        --accent-green: #4ade80;      /* Success/Low risk */
        --accent-amber: #fbbf24;      /* Warning/Medium risk */
        --accent-orange: #fb923c;     /* High risk */
        --accent-red: #f87171;        /* Critical/Error */

        /* Semantic Surfaces (dark-appropriate) */
        --surface-info: rgba(59, 130, 246, 0.12);
        --surface-success: rgba(34, 197, 94, 0.12);
        --surface-warning: rgba(245, 158, 11, 0.12);
        --surface-error: rgba(239, 68, 68, 0.12);

        /* Borders */
        --border-subtle: #30363d;
        --border-default: #3d444d;

        /* Spacing */
        --spacing-xs: 0.25rem;
        --spacing-sm: 0.5rem;
        --spacing-md: 1rem;
        --spacing-lg: 1.5rem;
        --spacing-xl: 2rem;

        /* Typography */
        --font-size-sm: 0.875rem;
        --font-size-base: 1rem;
        --font-size-lg: 1.125rem;
        --font-size-xl: 1.5rem;
        --font-size-2xl: 2rem;

        /* Radius */
        --radius-sm: 4px;
        --radius-md: 6px;
        --radius-lg: 8px;
    }

    /* ========================================
       COMPONENT STYLES
       ======================================== */

    /* Main Header */
    .main-header {
        font-size: var(--font-size-2xl);
        font-weight: 700;
        color: var(--text-primary);
        margin-bottom: var(--spacing-sm);
        letter-spacing: -0.02em;
    }

    /* Sub Header */
    .sub-header {
        color: var(--text-secondary);
        font-size: var(--font-size-base);
        margin-bottom: var(--spacing-xl);
        line-height: 1.5;
    }

    /* Metric Card */
    .metric-card {
        background-color: var(--surface-card);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-lg);
        padding: var(--spacing-md);
        margin: var(--spacing-sm) 0;
    }

    /* Risk Level Indicators - bright colors for visibility */
    .risk-low {
        color: var(--accent-green);
        font-weight: 600;
    }
    .risk-medium {
        color: var(--accent-amber);
        font-weight: 600;
    }
    .risk-high {
        color: var(--accent-orange);
        font-weight: 600;
    }
    .risk-critical {
        color: var(--accent-red);
        font-weight: 600;
    }

    /* Anti-pattern Cards - Dark surfaces with colored borders */
    .antipattern-critical {
        background-color: var(--surface-error);
        border-left: 4px solid var(--accent-red);
        color: var(--text-primary);
    }
    .antipattern-severe {
        background-color: var(--surface-warning);
        border-left: 4px solid var(--accent-orange);
        color: var(--text-primary);
    }
    .antipattern-warning {
        background-color: rgba(251, 191, 36, 0.1);
        border-left: 4px solid var(--accent-amber);
        color: var(--text-primary);
    }
    .antipattern-info {
        background-color: var(--surface-info);
        border-left: 4px solid var(--accent-blue);
        color: var(--text-primary);
    }

    /* Antipattern card content styling */
    .antipattern-critical p,
    .antipattern-severe p,
    .antipattern-warning p,
    .antipattern-info p {
        color: var(--text-secondary);
        margin-top: var(--spacing-sm);
        line-height: 1.5;
    }

    .antipattern-critical strong,
    .antipattern-severe strong,
    .antipattern-warning strong,
    .antipattern-info strong {
        color: var(--text-primary);
    }

    .antipattern-critical small,
    .antipattern-severe small,
    .antipattern-warning small,
    .antipattern-info small {
        color: var(--text-tertiary);
        font-size: var(--font-size-sm);
    }

    .antipattern-severity {
        color: var(--text-tertiary);
        font-weight: 500;
    }

    /* ========================================
       GOVERNANCE NOTICE BANNER
       Premium callout styling for dark theme
       ======================================== */
    .governance-notice {
        background-color: var(--surface-info);
        border: 1px solid rgba(96, 165, 250, 0.3);
        border-left: 4px solid var(--accent-blue);
        border-radius: 0 var(--radius-md) var(--radius-md) 0;
        padding: var(--spacing-md) var(--spacing-lg);
        margin: var(--spacing-md) 0 var(--spacing-xl) 0;
    }

    .governance-notice-title {
        color: var(--accent-blue);
        font-weight: 600;
        font-size: var(--font-size-base);
        margin-bottom: var(--spacing-xs);
        display: flex;
        align-items: center;
        gap: var(--spacing-sm);
    }

    .governance-notice-content {
        color: var(--text-secondary);
        font-size: var(--font-size-sm);
        line-height: 1.6;
        margin: 0;
    }

    .governance-notice-content strong {
        color: var(--text-primary);
    }

    /* ========================================
       UTILITY CLASSES
       ======================================== */
    .text-primary { color: var(--text-primary); }
    .text-secondary { color: var(--text-secondary); }
    .text-muted { color: var(--text-tertiary); }

    /* Section headers */
    .section-label {
        color: var(--text-secondary);
        font-size: var(--font-size-sm);
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: var(--spacing-sm);
    }
</style>
""", unsafe_allow_html=True)


def main():
    # Header
    st.markdown('<div class="main-header">🎯 Blind Spot 3 - Strategy Review</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-header">Governance-first monetization strategy evaluation. '
        'This is NOT a dashboard — it\'s a strategy review screen.</div>',
        unsafe_allow_html=True
    )

    # Governance notice
    st.markdown("""
    <div class="governance-notice">
        <div class="governance-notice-title">
            ⚖️ Governance Notice
        </div>
        <p class="governance-notice-content">
            All evaluations are <strong>deterministic</strong> and <strong>auditable</strong>.
            Recommendations require human approval before implementation.
            No automatic write-back to production systems.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Sidebar for configuration
    with st.sidebar:
        st.header("Strategy Context")

        # Game archetype
        archetype = st.selectbox(
            "Game Archetype",
            options=[a.value for a in GameArchetype],
            index=1,  # Default to casual
            help="The monetization archetype determines baseline expectations"
        )

        # Lifecycle stage
        lifecycle = st.selectbox(
            "Lifecycle Stage",
            options=[l.value for l in LifecycleStage],
            index=2,  # Default to maturity
            help="Current lifecycle stage affects threshold tolerances"
        )

        # Trust posture
        trust_posture = st.selectbox(
            "Trust Posture",
            options=[t.value for t in TrustPosture],
            index=1,  # Default to balanced
            help="Declared trust posture for threshold comparison"
        )

        st.divider()

        # Mode selection
        shadow_mode = st.checkbox(
            "Shadow Mode",
            value=True,
            help="Run in simulation mode (recommended for testing)"
        )

        enable_ai = st.checkbox(
            "Enable AI Narrative",
            value=False,
            help="Generate AI-assisted summary (does not affect recommendations)"
        )

        if enable_ai:
            ai_provider = st.selectbox(
                "AI Provider",
                options=["mock", "openai"],
                index=0,
                help="Select AI provider. Set OPENAI_API_KEY env var for openai."
            )
        else:
            ai_provider = "mock"

        st.divider()

        # About section
        st.markdown("### About")
        st.markdown("""
        **Blind Spot 3** evaluates monetization strategy posture.

        It is DISTINCT from:
        - **Blind Spot 1**: Per-player decisions
        - **Blind Spot 2**: System analytics dashboards

        [View Documentation](https://example.com/docs)
        """)

    # Main content area
    tab1, tab2, tab3 = st.tabs(["📋 Input Snapshot", "📊 Evaluation Result", "📜 Audit Trail"])

    with tab1:
        st.subheader("Strategy Snapshot Input")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("#### Game Identification")
            game_id = st.text_input("Game ID", value="my-game-001")

            st.markdown("#### Revenue Metrics")
            arpdau = st.number_input("ARPDAU (USD)", min_value=0.0, max_value=10.0, value=0.15, step=0.01)
            payer_conversion = st.number_input("Payer Conversion Rate (%)", min_value=0.0, max_value=100.0, value=3.5, step=0.1)
            whale_share = st.number_input("Whale Share (%)", min_value=0.0, max_value=100.0, value=45.0, step=1.0)

            st.markdown("#### Retention Metrics")
            d1_retention = st.number_input("D1 Retention (%)", min_value=0.0, max_value=100.0, value=42.0, step=1.0)
            d7_retention = st.number_input("D7 Retention (%)", min_value=0.0, max_value=100.0, value=18.0, step=1.0)
            d30_retention = st.number_input("D30 Retention (%)", min_value=0.0, max_value=100.0, value=8.0, step=1.0)

        with col2:
            st.markdown("#### Trust Indicators")
            refund_rate = st.number_input("Refund Rate (%)", min_value=0.0, max_value=100.0, value=1.2, step=0.1)
            complaint_rate = st.number_input("Complaint Rate (%)", min_value=0.0, max_value=100.0, value=0.5, step=0.1)

            st.markdown("#### Engagement & Friction")
            offer_frequency = st.number_input("Daily Offer Frequency", min_value=0.0, max_value=20.0, value=4.0, step=0.5)
            friction_score = st.slider("Friction Score", min_value=0.0, max_value=10.0, value=5.5, step=0.5)
            session_length = st.number_input("Avg Session Length (min)", min_value=0.0, max_value=120.0, value=12.0, step=1.0)

            st.markdown("#### Economy Health")
            inflation_index = st.number_input("Economy Inflation Index", min_value=0.5, max_value=2.0, value=1.05, step=0.01)

        st.divider()

        # JSON upload option
        st.markdown("#### Or Upload JSON Snapshot")
        uploaded_file = st.file_uploader("Upload StrategySnapshot JSON", type=["json"])

        if uploaded_file is not None:
            try:
                snapshot_data = json.load(uploaded_file)
                st.success("JSON loaded successfully!")
                st.json(snapshot_data)
                # Update form values from JSON
                if "game_id" in snapshot_data:
                    game_id = snapshot_data["game_id"]
            except Exception as e:
                st.error(f"Error loading JSON: {e}")
                uploaded_file = None

        st.divider()

        # Run evaluation button
        if st.button("🎯 Run Strategy Evaluation", type="primary", use_container_width=True):
            try:
                # Validate retention order
                if d7_retention > d1_retention or d30_retention > d7_retention:
                    st.error("Retention must decrease over time (D1 >= D7 >= D30)")
                else:
                    # Build snapshot
                    if uploaded_file is not None:
                        snapshot = StrategySnapshot.model_validate(snapshot_data)
                    else:
                        snapshot = StrategySnapshot(
                            game_id=game_id,
                            archetype=GameArchetype(archetype),
                            lifecycle_stage=LifecycleStage(lifecycle),
                            trust_posture=TrustPosture(trust_posture),
                            arpdau=arpdau,
                            payer_conversion_rate=payer_conversion,
                            whale_share_pct=whale_share,
                            retention=RetentionMetrics(d1=d1_retention, d7=d7_retention, d30=d30_retention),
                            refund_rate=refund_rate,
                            complaint_rate=complaint_rate,
                            offer_frequency_daily=offer_frequency,
                            friction_score=friction_score,
                            avg_session_length_min=session_length,
                            economy_inflation_index=inflation_index,
                        )

                    # Store in session state
                    st.session_state["snapshot"] = snapshot

                    # Get API key from environment if using openai provider
                    ai_api_key = None
                    if enable_ai and ai_provider == "openai":
                        ai_api_key = os.environ.get("OPENAI_API_KEY")
                        if not ai_api_key:
                            st.warning("OPENAI_API_KEY not set, using mock provider")
                            ai_provider = "mock"

                    # Run evaluation
                    with st.spinner("Running deterministic evaluation..."):
                        if shadow_mode:
                            runner = ShadowModeRunner(
                                enable_ai_narrative=enable_ai,
                                ai_provider=ai_provider,
                                ai_api_key=ai_api_key,
                            )
                            result = runner.evaluate(snapshot)
                        else:
                            evaluator = StrategyEvaluator(
                                shadow_mode=False,
                                enable_ai_narrative=enable_ai,
                                ai_provider=ai_provider,
                                ai_api_key=ai_api_key,
                            )
                            result = evaluator.evaluate(snapshot)
                            st.session_state["audit_logs"] = evaluator.get_audit_logs()

                    st.session_state["result"] = result
                    st.session_state["run_config"] = {
                        "ai_requested": enable_ai,
                        "shadow_mode": shadow_mode,
                        "ai_provider": ai_provider,
                        "snapshot_id": snapshot.snapshot_id,
                    }
                    st.success("Evaluation complete! See Results tab.")

                    # Debug info (TASK 2)
                    st.caption(
                        f"Config: ai_requested={enable_ai}, shadow_mode={shadow_mode}, "
                        f"ai_status={result.ai_status.value}, evaluation_id={result.evaluation_id}"
                    )

            except Exception as e:
                st.error(f"Evaluation error: {e}")

    with tab2:
        st.subheader("Strategy Evaluation Result")

        if "result" not in st.session_state:
            st.info("Run an evaluation in the Input tab to see results here.")
        else:
            result = st.session_state["result"]

            # Shadow mode warning
            if result.shadow_mode:
                st.warning("⚠️ SHADOW MODE: This is a simulation - not for production use.")

            # Header info
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Evaluation ID", result.evaluation_id)
            with col2:
                st.metric("Ruleset Version", f"v{result.ruleset_version}")
            with col3:
                st.metric("Confidence", f"{result.confidence.score:.0f}%")
            with col4:
                # Display AI status with color coding
                ai_status_colors = {
                    "disabled": "gray",
                    "requested": "blue",
                    "generated": "green",
                    "failed_validation": "orange",
                    "failed_grounding": "orange",
                    "error": "red",
                }
                ai_status_val = result.ai_status.value
                st.metric("AI Status", ai_status_val.upper())

            st.divider()

            # Health Score
            st.markdown("### Health Score")

            health = result.current_posture.health_score
            if health >= 80:
                health_color = "green"
                health_label = "Healthy"
            elif health >= 60:
                health_color = "orange"
                health_label = "Moderate"
            elif health >= 40:
                health_color = "orange"
                health_label = "Concerning"
            else:
                health_color = "red"
                health_label = "Critical"

            col1, col2, col3, col4, col5 = st.columns(5)
            with col1:
                st.metric(
                    "Overall Health",
                    f"{health:.1f}/100",
                    delta=health_label,
                    delta_color="normal" if health >= 60 else "inverse"
                )
            with col2:
                st.metric("Retention", f"{result.current_posture.retention_score:.1f}/25")
            with col3:
                st.metric("Monetization", f"{result.current_posture.monetization_score:.1f}/25")
            with col4:
                st.metric("Trust", f"{result.current_posture.trust_score:.1f}/25")
            with col5:
                st.metric("Economy", f"{result.current_posture.economy_score:.1f}/25")

            # Risk indicators
            col1, col2, col3 = st.columns(3)
            with col1:
                risk_level = result.current_posture.risk_level.value.upper()
                st.markdown(f"**Risk Level:** <span class='risk-{result.current_posture.risk_level.value}'>{risk_level}</span>", unsafe_allow_html=True)
            with col2:
                st.markdown(f"**Lifecycle Fit:** {result.current_posture.lifecycle_fit:.0f}%")
            with col3:
                st.markdown(f"**Trust Alignment:** {result.current_posture.trust_alignment:.0f}%")

            st.divider()

            # Anti-patterns
            st.markdown("### Detected Anti-Patterns")

            if result.detected_antipatterns:
                for ap in result.detected_antipatterns:
                    severity_class = f"antipattern-{ap.severity.value}"
                    with st.container():
                        st.markdown(f"""
                        <div class="{severity_class}" style="padding: 1rem; margin: 0.5rem 0; border-radius: 6px;">
                            <strong>{ap.pattern_name}</strong>
                            <span class="antipattern-severity"> ({ap.severity.value})</span><br/>
                            <small>{ap.threshold_breached}</small>
                            <p>{ap.description}</p>
                        </div>
                        """, unsafe_allow_html=True)
            else:
                st.success("✓ No anti-patterns detected")

            st.divider()

            # Recommendations
            st.markdown("### Recommendations")
            st.caption("All recommendations require human approval before implementation.")

            if result.recommendations:
                for i, rec in enumerate(result.recommendations, 1):
                    priority_colors = {
                        "urgent": "🔴",
                        "high": "🟠",
                        "medium": "🟡",
                        "low": "🔵",
                    }
                    priority_icon = priority_colors.get(rec.priority.value, "⚪")

                    with st.expander(f"{priority_icon} {i}. {rec.action}", expanded=(i <= 2)):
                        st.markdown(f"**Priority:** {rec.priority.value.upper()}")
                        st.markdown(f"**Timeline:** {rec.suggested_timeline}")
                        st.markdown("---")
                        st.markdown(f"**Rationale:** {rec.rationale}")
                        st.markdown(f"**Expected Impact:** {rec.expected_impact}")
                        st.markdown(f"**Risk if Ignored:** {rec.risk_if_ignored}")

                        if rec.requires_approval:
                            st.info("⚖️ This action requires human approval before implementation.")
            else:
                st.info("No specific recommendations at this time.")

            st.divider()

            # AI Narrative (if enabled)
            if result.ai_strategy_narrative:
                # New structured AI narrative
                st.markdown("### AI Strategy Narrative")
                st.caption("AI-generated analysis (does not affect deterministic recommendations)")

                narrative = result.ai_strategy_narrative

                # Executive Summary
                st.markdown("#### Executive Summary")
                st.markdown(narrative.get("executive_summary", "N/A"))

                # What This Means
                with st.expander("📖 What This Means", expanded=True):
                    st.markdown(narrative.get("what_this_means", "N/A"))

                # Evidence Trace
                if narrative.get("evidence_trace"):
                    with st.expander("📊 Evidence Trace", expanded=False):
                        for evidence in narrative.get("evidence_trace", []):
                            st.markdown(f"- **{evidence.get('metric_name', 'N/A')}**: {evidence.get('citation', 'N/A')}")

                # Tradeoffs
                if narrative.get("tradeoffs"):
                    with st.expander("⚖️ Tradeoffs", expanded=False):
                        for tradeoff in narrative.get("tradeoffs", []):
                            st.markdown(f"- {tradeoff}")

                # Risks
                if narrative.get("risks"):
                    with st.expander("⚠️ Risks", expanded=False):
                        for risk in narrative.get("risks", []):
                            st.markdown(f"- {risk}")

                # Recommended Questions
                if narrative.get("recommended_questions"):
                    with st.expander("❓ Recommended Questions", expanded=True):
                        for q in narrative.get("recommended_questions", []):
                            st.markdown(f"- {q}")

                # Safe Experiments
                if narrative.get("safe_experiments"):
                    with st.expander("🧪 Safe Experiments", expanded=False):
                        for exp in narrative.get("safe_experiments", []):
                            st.markdown(f"- {exp}")

                # Uncertainties
                if narrative.get("uncertainties"):
                    with st.expander("❔ Uncertainties", expanded=False):
                        for unc in narrative.get("uncertainties", []):
                            st.markdown(f"- {unc}")

                # Disclaimer
                if narrative.get("disclaimer"):
                    st.info(f"⚖️ {narrative.get('disclaimer')}")

                # AI Audit Info
                if result.ai_audit_info:
                    audit = result.ai_audit_info
                    st.caption(
                        f"AI Model: {audit.get('model_id', 'N/A')} | "
                        f"Latency: {audit.get('latency_ms', 'N/A')}ms | "
                        f"Validation: {'✓ Passed' if audit.get('validation_passed') else '✗ Failed'}"
                    )

            elif result.ai_narrative:
                # Legacy AI narrative
                st.markdown("### AI Summary")
                st.caption("AI-generated summary (does not affect deterministic recommendations)")
                st.markdown(result.ai_narrative)

                if result.ai_questions:
                    st.markdown("**Suggested Questions:**")
                    for q in result.ai_questions:
                        st.markdown(f"- {q}")

            # Confidence details
            st.markdown("### Confidence Assessment")
            st.markdown(f"_{result.confidence.calibration_note}_")
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Data Completeness", f"{result.confidence.data_completeness:.0f}%")
            with col2:
                st.metric("Rule Coverage", f"{result.confidence.rule_coverage:.0f}%")

            # Download result
            st.divider()
            st.download_button(
                "📥 Download Full Recommendation JSON",
                data=result.model_dump_json(indent=2),
                file_name=f"recommendation_{result.evaluation_id}.json",
                mime="application/json",
            )

    with tab3:
        st.subheader("Audit Trail")

        if "audit_logs" not in st.session_state or not st.session_state["audit_logs"]:
            st.info("Run an evaluation (not in shadow mode) to see audit logs here.")
        else:
            logs = st.session_state["audit_logs"]

            st.markdown(f"**Total Entries:** {len(logs)}")

            for log in logs:
                with st.expander(f"{log.action.value} - {log.timestamp.isoformat()}", expanded=False):
                    st.json(log.model_dump())

        st.divider()

        # Explanation trace
        if "result" in st.session_state:
            result = st.session_state["result"]
            st.markdown("### Explanation Trace")
            st.caption("Step-by-step logic trace for auditability")

            if st.checkbox("Show detailed trace"):
                for step in result.explanation_trace:
                    with st.expander(f"Step {step.step_number}: {step.component} - {step.operation}"):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.markdown("**Inputs:**")
                            st.json(step.inputs)
                        with col2:
                            st.markdown("**Output:**")
                            st.json(step.output)
                        if step.rule_applied:
                            st.markdown(f"**Rule Applied:** `{step.rule_applied}`")


if __name__ == "__main__":
    main()
