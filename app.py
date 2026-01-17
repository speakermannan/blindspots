"""
Blindspots - Unified Strategy Suite for Game Developers

A single coherent product addressing three strategic blind spots:
1. Decision Ownership - Per-player execution with governance
2. System Intelligence - Read-only analytics and insights
3. Strategy Ownership - Strategy posture and recommendations

Entry point: streamlit run app.py
"""

import streamlit as st
import sys
from pathlib import Path

# Add project root to path
ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from shared.theme import inject_theme


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Blindspots - Strategy Suite",
    page_icon="",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Inject unified theme
inject_theme()


# ============================================================
# NAVIGATION STATE
# ============================================================

if "current_module" not in st.session_state:
    st.session_state.current_module = "overview"


# ============================================================
# OVERVIEW PAGE
# ============================================================

def render_overview():
    """Render the overview/landing page."""

    # Hero section
    st.markdown("""
    <div class="overview-hero">
        <h1>Blindspots</h1>
        <p>
            Strategic intelligence suite for game monetization.
            Deterministic truth first. AI amplification second.
            Human judgment always.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # The Story
    st.markdown("### The Strategy Journey")
    st.markdown("""
    <p style="color: var(--text-secondary); margin-bottom: 1.5rem; max-width: 800px;">
        Most game studios operate with three blind spots in their monetization strategy.
        This suite surfaces each blind spot with deterministic analysis, clear governance,
        and optional AI explanation layers.
    </p>
    """, unsafe_allow_html=True)

    # Module cards
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("""
        <div class="module-card">
            <div class="module-tag">Start Here</div>
            <h3>Strategy Ownership</h3>
            <p>
                <strong>What it does:</strong> Evaluates your current monetization
                posture against anti-patterns and trust thresholds. Generates
                bounded recommendations for the next strategic move.
            </p>
            <p style="margin-top: 0.75rem;">
                <strong>What it doesn't do:</strong> Execute changes. Push to production.
                Replace human strategy decisions.
            </p>
            <p style="margin-top: 0.75rem; color: var(--accent-blue); font-weight: 500;">
                RECOMMENDS (human approval required)
            </p>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div class="module-card">
            <div class="module-tag">Then</div>
            <h3>System Intelligence</h3>
            <p>
                <strong>What it does:</strong> Provides read-only analytics across
                cohorts, time windows, and decision types. Surfaces anomalies,
                trends, and pattern clusters with confidence intervals.
            </p>
            <p style="margin-top: 0.75rem;">
                <strong>What it doesn't do:</strong> Make decisions. Target players.
                Modify any system state.
            </p>
            <p style="margin-top: 0.75rem; color: var(--accent-green); font-weight: 500;">
                DISPLAYS (read-only)
            </p>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown("""
        <div class="module-card">
            <div class="module-tag">Finally</div>
            <h3>Decision Ownership</h3>
            <p>
                <strong>What it does:</strong> Executes per-player monetization
                decisions with fairness guardrails, confidence scoring, and
                full audit trails. Human-reviewable shadow mode.
            </p>
            <p style="margin-top: 0.75rem;">
                <strong>What it doesn't do:</strong> Auto-deploy without review.
                Circumvent guardrails. Hide its reasoning.
            </p>
            <p style="margin-top: 0.75rem; color: var(--accent-amber); font-weight: 500;">
                EXECUTES (with guardrails)
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 2rem;'></div>", unsafe_allow_html=True)

    # Principles
    st.markdown("### Non-Negotiable Principles")

    principles = [
        ("Deterministic Truth First", "Every output is reproducible. Same inputs always produce same outputs."),
        ("AI is Amplification Only", "AI explains and synthesizes, but never replaces deterministic logic."),
        ("Human Judgment Always", "Recommendations require approval. No auto-write to production."),
        ("Full Auditability", "Every evaluation has an ID, versioned ruleset, and explanation trace."),
        ("Clear Separation", "Execution, insight, and strategy are distinct concerns with hard boundaries."),
    ]

    cols = st.columns(len(principles))
    for i, (title, desc) in enumerate(principles):
        with cols[i]:
            st.markdown(f"""
            <div style="padding: 1rem; background: var(--surface-card); border-radius: 8px; height: 100%;">
                <div style="color: var(--accent-blue); font-weight: 600; margin-bottom: 0.5rem;">
                    {title}
                </div>
                <div style="color: var(--text-secondary); font-size: 0.875rem;">
                    {desc}
                </div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<div style='height: 2rem;'></div>", unsafe_allow_html=True)

    # Quick start
    st.markdown("### Quick Start")
    st.markdown("""
    <div style="color: var(--text-secondary);">
        Use the tabs above to navigate between modules. Each module operates independently
        but shares a unified data model and governance framework.
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.info("**Recommended path:** Start with Strategy Ownership to understand your current posture.")
    with col2:
        st.info("**Validation:** Use System Intelligence to verify strategy assumptions with data.")
    with col3:
        st.info("**Execution:** Use Decision Ownership when ready to execute per-player decisions.")


# ============================================================
# MODULE LOADERS
# ============================================================

def load_strategy_module():
    """Load Blind Spot 3 - Strategy Ownership."""
    try:
        # Add blindspot3/src to path for imports
        bs3_path = ROOT / "blindspot3" / "src"
        if str(bs3_path) not in sys.path:
            sys.path.insert(0, str(bs3_path))

        from blindspot3.streamlit_app import main as bs3_main
        bs3_main()
    except ImportError as e:
        st.error(f"Import error loading Strategy module: {e}")
        st.code(f"Missing module: {e.name if hasattr(e, 'name') else 'unknown'}")
        st.info("Install dependencies: `pip install -r requirements.txt`")
    except Exception as e:
        import traceback
        st.error(f"Error loading Strategy module: {e}")
        with st.expander("Full traceback"):
            st.code(traceback.format_exc())


def load_intelligence_module():
    """Load Blind Spot 2 - System Intelligence."""
    try:
        # Add blindspot2 to path for imports
        bs2_path = ROOT / "blindspot2"
        if str(bs2_path) not in sys.path:
            sys.path.insert(0, str(bs2_path))

        from blindspot2.app.main import main as bs2_main
        bs2_main()
    except ImportError as e:
        st.error(f"Import error loading Intelligence module: {e}")
        st.code(f"Missing module: {e.name if hasattr(e, 'name') else 'unknown'}")
        st.info("Install dependencies: `pip install -r requirements.txt`")
    except Exception as e:
        import traceback
        st.error(f"Error loading Intelligence module: {e}")
        with st.expander("Full traceback"):
            st.code(traceback.format_exc())


def load_decision_module():
    """Load Blind Spot 1 - Decision Ownership."""
    try:
        # Add blindspot1 to path for imports
        bs1_path = ROOT / "blindspot1"
        if str(bs1_path) not in sys.path:
            sys.path.insert(0, str(bs1_path))

        from blindspot1.app import main as bs1_main
        bs1_main()
    except ImportError as e:
        st.error(f"Import error loading Decision module: {e}")
        st.code(f"Missing module: {e.name if hasattr(e, 'name') else 'unknown'}")
        st.info("Install dependencies: `pip install -r requirements.txt`")
    except Exception as e:
        import traceback
        st.error(f"Error loading Decision module: {e}")
        with st.expander("Full traceback"):
            st.code(traceback.format_exc())


# ============================================================
# MAIN NAVIGATION
# ============================================================

def main():
    """Main application entry point."""

    # Tab-based navigation
    tabs = st.tabs([
        "Overview",
        "Strategy Ownership",
        "System Intelligence",
        "Decision Ownership"
    ])

    with tabs[0]:
        render_overview()

    with tabs[1]:
        load_strategy_module()

    with tabs[2]:
        load_intelligence_module()

    with tabs[3]:
        load_decision_module()


if __name__ == "__main__":
    main()
