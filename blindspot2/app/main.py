"""
Blind Spot 2 - Streamlit Application

Analytics + Insight dashboard for understanding decision effectiveness
across games, segments, and time windows.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
import sys
from pathlib import Path

# Add parent directory to path for imports (works both standalone and embedded)
_bs2_root = Path(__file__).parent.parent
if str(_bs2_root) not in sys.path:
    sys.path.insert(0, str(_bs2_root))

from analytics.engine import AnalyticsEngine, load_decisions, MIN_SAMPLE_SIZE
from ai.insights import AIInsightsEngine

# Flag to control standalone vs embedded mode
_STANDALONE = __name__ == "__main__"

# Page config - only when running standalone
if _STANDALONE:
    st.set_page_config(
        page_title="Blind Spot 2",
        page_icon="",
        layout="wide",
        initial_sidebar_state="expanded"
    )

def _inject_custom_css():
    """Inject custom CSS for standalone mode."""
    st.markdown("""
    <style>
        .main-header {
            font-size: 2rem;
            font-weight: 600;
            color: #1f2937;
            margin-bottom: 0.5rem;
        }
        .sub-header {
            font-size: 1rem;
            color: #6b7280;
            margin-bottom: 2rem;
        }
        .metric-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 1.5rem;
            border-radius: 12px;
            color: white;
        }
        .stMetric {
            background-color: #f8fafc;
            padding: 1rem;
            border-radius: 8px;
            border: 1px solid #e2e8f0;
        }
        .reliability-warning {
            background-color: #fef3c7;
            border-left: 4px solid #f59e0b;
            padding: 0.75rem;
            margin: 0.5rem 0;
            border-radius: 0 8px 8px 0;
            font-size: 0.875rem;
        }
        .anomaly-high {
            background-color: #fee2e2;
            border-left: 4px solid #ef4444;
            padding: 0.75rem;
            margin: 0.5rem 0;
            border-radius: 0 8px 8px 0;
        }
        .anomaly-medium {
            background-color: #fef3c7;
            border-left: 4px solid #f59e0b;
            padding: 0.75rem;
            margin: 0.5rem 0;
            border-radius: 0 8px 8px 0;
        }
        .insight-box {
            background-color: #f0fdf4;
            border: 1px solid #86efac;
            padding: 1rem;
            border-radius: 8px;
            margin: 1rem 0;
        }
    </style>
    """, unsafe_allow_html=True)

# Only inject CSS when running standalone
if _STANDALONE:
    _inject_custom_css()


@st.cache_data
def load_data():
    """Load the decisions data."""
    data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'decisions.csv')
    if os.path.exists(data_path):
        return load_decisions(data_path)
    return None


def format_pct(value, decimals=1):
    """Format as percentage."""
    if value is None:
        return "N/A"
    return f"{value * 100:.{decimals}f}%"


def format_delta(value, decimals=1, as_pct=True):
    """Format delta with sign and color indicator."""
    if value is None:
        return "N/A", "gray"
    if as_pct:
        formatted = f"{value * 100:+.{decimals}f}%"
    else:
        formatted = f"{value:+.{decimals}f}"

    color = "green" if value > 0 else "red" if value < 0 else "gray"
    return formatted, color


def render_scoreboard(engine: AnalyticsEngine, time_window: int):
    """Render the main scoreboard view."""
    scoreboard = engine.compute_scoreboard(time_window)
    overall = scoreboard['overall']

    # Top-level metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Total Decisions",
            f"{overall['total_decisions']:,}",
            help="Total number of decisions in the selected time window"
        )

    with col2:
        success = overall['success_rate']
        st.metric(
            "Success Rate",
            format_pct(success['value']),
            help=f"95% CI: [{format_pct(success['ci_lower'])} - {format_pct(success['ci_upper'])}]"
        )
        if not success.get('is_reliable', True):
            st.caption("⚠️ Low sample size")

    with col3:
        ret7 = overall.get('retention_7d', {})
        st.metric(
            "7-Day Retention",
            format_pct(ret7.get('value')),
            help="Players active within 7 days after decision"
        )

    with col4:
        ret30 = overall.get('retention_30d', {})
        st.metric(
            "30-Day Retention",
            format_pct(ret30.get('value')),
            help="Players active within 30 days after decision"
        )

    st.divider()

    # By Decision Type
    st.subheader("Performance by Decision Type")

    by_dt = pd.DataFrame(scoreboard['by_decision_type'])
    if len(by_dt) > 0:
        col1, col2 = st.columns([2, 1])

        with col1:
            fig = px.bar(
                by_dt,
                x='decision_type',
                y=['success_rate', 'retention_7d_rate', 'retention_30d_rate'],
                barmode='group',
                labels={'value': 'Rate', 'variable': 'Metric'},
                color_discrete_sequence=['#6366f1', '#22c55e', '#0ea5e9']
            )
            fig.update_layout(
                height=300,
                margin=dict(l=20, r=20, t=30, b=20),
                legend=dict(orientation="h", yanchor="bottom", y=1.02)
            )
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.dataframe(
                by_dt[['decision_type', 'decision_volume', 'success_rate', 'is_reliable']].rename(
                    columns={
                        'decision_type': 'Type',
                        'decision_volume': 'Volume',
                        'success_rate': 'Success',
                        'is_reliable': 'Reliable'
                    }
                ),
                hide_index=True,
                use_container_width=True
            )

    # By Lifecycle Stage
    st.subheader("Performance by Lifecycle Stage")

    by_lc = pd.DataFrame(scoreboard['by_lifecycle'])
    if len(by_lc) > 0:
        col1, col2 = st.columns([2, 1])

        with col1:
            fig = px.bar(
                by_lc,
                x='lifecycle_stage',
                y='success_rate',
                color='retention_30d_rate',
                labels={'success_rate': 'Success Rate', 'retention_30d_rate': '30d Retention'},
                color_continuous_scale='Viridis'
            )
            fig.update_layout(
                height=300,
                margin=dict(l=20, r=20, t=30, b=20)
            )
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            stage_order = ['new', 'active', 'at_risk', 'dormant', 'reactivated']
            by_lc['lifecycle_stage'] = pd.Categorical(by_lc['lifecycle_stage'], categories=stage_order, ordered=True)
            by_lc = by_lc.sort_values('lifecycle_stage')
            st.dataframe(
                by_lc[['lifecycle_stage', 'decision_volume', 'success_rate', 'retention_30d_rate']].rename(
                    columns={
                        'lifecycle_stage': 'Stage',
                        'decision_volume': 'Volume',
                        'success_rate': 'Success',
                        'retention_30d_rate': 'Ret 30d'
                    }
                ),
                hide_index=True,
                use_container_width=True
            )

    # Top/Bottom performers
    st.subheader("Top & Bottom Performers")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Top Performers** (by success rate)")
        top_df = pd.DataFrame(scoreboard['top_performers'])
        if len(top_df) > 0:
            top_df['success_rate'] = top_df['success_rate'].apply(lambda x: f"{x:.1%}")
            st.dataframe(top_df, hide_index=True, use_container_width=True)
        else:
            st.info("Insufficient data for reliable top performers")

    with col2:
        st.markdown("**Bottom Performers** (by success rate)")
        bottom_df = pd.DataFrame(scoreboard['bottom_performers'])
        if len(bottom_df) > 0:
            bottom_df['success_rate'] = bottom_df['success_rate'].apply(lambda x: f"{x:.1%}")
            st.dataframe(bottom_df, hide_index=True, use_container_width=True)
        else:
            st.info("Insufficient data for reliable bottom performers")


def render_comparisons(engine: AnalyticsEngine, time_window: int, selected_game: str):
    """Render cohort comparison views."""

    # Peer comparison
    st.subheader("Peer Group Comparison")
    st.caption("Compare selected game against others in the same genre")

    peer_comparison = engine.compute_peer_baseline(selected_game, time_window)

    if 'error' not in peer_comparison:
        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                f"{selected_game} Success Rate",
                format_pct(peer_comparison['success_rate']['target']['value'])
            )

        with col2:
            st.metric(
                f"{peer_comparison['target_genre']} Peers Success Rate",
                format_pct(peer_comparison['success_rate']['peer']['value'])
            )

        with col3:
            delta = peer_comparison['success_rate'].get('delta_pct')
            delta_str, color = format_delta(delta / 100 if delta else None)
            st.metric(
                "Delta vs Peers",
                delta_str if delta else "N/A"
            )

        if not peer_comparison.get('peer_reliable'):
            st.warning(f"Peer group has fewer than {MIN_SAMPLE_SIZE} decisions. Comparison may be unreliable.")
    else:
        st.warning(peer_comparison['error'])

    st.divider()

    # Historical comparison (week-over-week)
    st.subheader("Historical Comparison")
    st.caption("Compare recent performance vs prior period")

    hist_comparison = engine.compute_historical_baseline(current_weeks=2, comparison_weeks=4)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"**Current Period**: {hist_comparison['current_period']['start']} to {hist_comparison['current_period']['end']}")
        st.markdown(f"Volume: {hist_comparison['current_period']['volume']:,} decisions")

        current_success = hist_comparison['success_rate']['current']['value']
        st.metric("Success Rate", format_pct(current_success))

    with col2:
        st.markdown(f"**Comparison Period**: {hist_comparison['comparison_period']['start']} to {hist_comparison['comparison_period']['end']}")
        st.markdown(f"Volume: {hist_comparison['comparison_period']['volume']:,} decisions")

        delta_pct = hist_comparison['success_rate'].get('delta_pct')
        delta_str = f"{delta_pct:+.1f}% vs baseline" if delta_pct else "N/A"
        st.metric("Change", delta_str)

    if not hist_comparison.get('comparison_reliable'):
        st.warning("Historical comparison period has limited data. Results may be unreliable.")

    st.divider()

    # Cohort uplift/decline
    st.subheader("Cohort Performance vs Baseline")

    dimension = st.selectbox(
        "Compare by dimension",
        ['decision_type', 'lifecycle_stage', 'genre', 'game_id'],
        index=0
    )

    cohort_df = engine.compute_cohort_comparison(dimension, time_window)

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=cohort_df[dimension],
        y=cohort_df['success_rate_delta'],
        name='Success Rate Delta',
        marker_color=cohort_df['success_rate_delta'].apply(
            lambda x: '#22c55e' if x > 0 else '#ef4444'
        )
    ))

    fig.add_hline(y=0, line_dash="dash", line_color="gray")

    fig.update_layout(
        title=f"Success Rate Delta vs Overall Baseline by {dimension}",
        yaxis_title="Delta (pp)",
        height=400
    )

    st.plotly_chart(fig, use_container_width=True)

    # Show data table
    with st.expander("View detailed data"):
        display_cols = [dimension, 'decision_volume', 'success_rate', 'success_rate_delta',
                       'retention_7d_rate', 'retention_7d_delta', 'is_reliable']
        st.dataframe(cohort_df[display_cols], hide_index=True, use_container_width=True)


def render_anomalies(engine: AnalyticsEngine):
    """Render anomaly detection view."""

    anomalies = engine.detect_anomalies(threshold_std=2.0)

    if len(anomalies) == 0:
        st.success("No significant anomalies detected in recent data.")
        return

    st.warning(f"Found {len(anomalies)} potential anomalies")

    # Group by severity
    high_severity = [a for a in anomalies if a.get('severity') == 'high']
    medium_severity = [a for a in anomalies if a.get('severity') == 'medium']

    if high_severity:
        st.subheader("High Severity Anomalies")
        for a in high_severity:
            cohort_info = f" in {a.get('dimension', 'overall')}: {a.get('cohort', 'all')}" if 'cohort' in a else ""
            st.markdown(f"""
            <div class="anomaly-high">
                <strong>{a['metric']}</strong>{cohort_info}<br>
                Current: {a['current_value']:.1%} | Historical: {a['historical_mean']:.1%}<br>
                Z-score: {a['z_score']} ({a['direction']})
            </div>
            """, unsafe_allow_html=True)

    if medium_severity:
        st.subheader("Medium Severity Anomalies")
        for a in medium_severity[:10]:  # Limit display
            cohort_info = f" in {a.get('dimension', 'overall')}: {a.get('cohort', 'all')}" if 'cohort' in a else ""
            st.markdown(f"""
            <div class="anomaly-medium">
                <strong>{a['metric']}</strong>{cohort_info}<br>
                Current: {a['current_value']:.1%} | Historical: {a['historical_mean']:.1%}<br>
                Z-score: {a['z_score']} ({a['direction']})
            </div>
            """, unsafe_allow_html=True)

    # Weekly trends chart
    st.subheader("Weekly Trends")

    weekly = engine.get_weekly_trends()

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(
        go.Scatter(x=weekly['week_start'], y=weekly['success_rate'],
                  mode='lines+markers', name='Success Rate'),
        secondary_y=False
    )

    fig.add_trace(
        go.Bar(x=weekly['week_start'], y=weekly['volume'],
              name='Volume', opacity=0.3),
        secondary_y=True
    )

    fig.update_layout(
        height=400,
        legend=dict(orientation="h", yanchor="bottom", y=1.02)
    )
    fig.update_yaxes(title_text="Success Rate", secondary_y=False)
    fig.update_yaxes(title_text="Volume", secondary_y=True)

    st.plotly_chart(fig, use_container_width=True)


def render_insights(engine: AnalyticsEngine, time_window: int):
    """Render AI-generated insights with Phase 2 capabilities."""

    # Toggle for AI mode
    use_ai = st.toggle("Enable AI Analysis (Phase 2)", value=True,
                      help="Uses pattern clustering and narrative synthesis")

    # Get data for AI analysis
    scoreboard = engine.compute_scoreboard(time_window)
    metrics_df = engine.aggregate_metrics(['game_id'], time_window)
    weekly_trends = engine.get_weekly_trends()
    anomalies = engine.detect_anomalies()

    if use_ai:
        # Initialize AI engine
        ai_engine = AIInsightsEngine(use_llm=False)  # Set to True if OpenAI key available

        # Run AI analysis
        ai_results = ai_engine.analyze(metrics_df, scoreboard, weekly_trends)

        # Narrative Summary
        st.subheader("Executive Summary")
        narrative = ai_results['narrative']

        st.markdown(f"""
        <div class="insight-box">
            {narrative['summary']}
            <br><br>
            <small style="color: #6b7280;"><strong>Confidence:</strong> {narrative['confidence']}</small>
        </div>
        """, unsafe_allow_html=True)

        # Key Findings
        if narrative['key_findings']:
            st.subheader("Key Findings")
            for i, finding in enumerate(narrative['key_findings'], 1):
                st.markdown(f"{i}. {finding}")

        # Pattern Discovery
        if ai_results['patterns']:
            st.subheader("Discovered Patterns")
            for pattern in ai_results['patterns']:
                confidence_color = {'high': '#22c55e', 'medium': '#f59e0b', 'low': '#ef4444'}
                st.markdown(f"""
                <div style="background-color: #f8fafc; padding: 1rem; border-radius: 8px; margin: 0.5rem 0; border-left: 4px solid {confidence_color.get(pattern['confidence'], '#6b7280')};">
                    <strong>{pattern['type'].replace('_', ' ').title()}</strong> ({pattern['confidence']} confidence)<br>
                    {pattern['description']}<br>
                    <small style="color: #6b7280;">Cohorts: {', '.join(pattern['cohorts'][:5])}{'...' if len(pattern['cohorts']) > 5 else ''}</small>
                </div>
                """, unsafe_allow_html=True)

        # Metric Citations
        with st.expander("View Metric Citations"):
            st.caption("All insights are grounded in these computed metrics:")
            for citation in narrative['citations']:
                st.code(citation)

    else:
        # Fallback to deterministic insights
        st.info("Showing deterministic insights only. Enable AI Analysis for pattern discovery and narrative synthesis.")

        insights = []

        # Insight 1: Best performing decision type
        by_dt = pd.DataFrame(scoreboard['by_decision_type'])
        if len(by_dt) > 0:
            reliable_dt = by_dt[by_dt['is_reliable']]
            if len(reliable_dt) > 0:
                best_dt = reliable_dt.loc[reliable_dt['success_rate'].idxmax()]
                worst_dt = reliable_dt.loc[reliable_dt['success_rate'].idxmin()]

                insights.append({
                    'title': 'Decision Type Performance',
                    'text': f"**{best_dt['decision_type']}** shows the highest success rate at "
                           f"{best_dt['success_rate']:.1%} ({best_dt['decision_volume']:,} decisions). "
                           f"**{worst_dt['decision_type']}** has the lowest at {worst_dt['success_rate']:.1%}.",
                    'metric_refs': [f"success_rate[{best_dt['decision_type']}]={best_dt['success_rate']:.3f}",
                                   f"success_rate[{worst_dt['decision_type']}]={worst_dt['success_rate']:.3f}"]
                })

        # Insight 2: Retention vs Success trade-off
        if len(by_dt) > 0:
            discount_data = by_dt[by_dt['decision_type'] == 'discount']
            no_action_data = by_dt[by_dt['decision_type'] == 'no_action']

            if len(discount_data) > 0 and len(no_action_data) > 0:
                discount_success = discount_data.iloc[0]['success_rate']
                discount_ret30 = discount_data.iloc[0].get('retention_30d_rate', 0)
                no_action_ret30 = no_action_data.iloc[0].get('retention_30d_rate', 0)

                if discount_success > 0.1 and discount_ret30 < no_action_ret30:
                    insights.append({
                        'title': 'Discount Trade-off Pattern',
                        'text': f"Discounts show higher immediate success ({discount_success:.1%}) but "
                               f"appear to correlate with lower 30-day retention ({discount_ret30:.1%}) "
                               f"compared to no-action baseline ({no_action_ret30:.1%}). This pattern "
                               f"is consistent with discount dependency effects in some cohorts.",
                        'metric_refs': [f"discount_success={discount_success:.3f}",
                                       f"discount_retention_30d={discount_ret30:.3f}",
                                       f"no_action_retention_30d={no_action_ret30:.3f}"]
                    })

        # Insight 3: Lifecycle stage patterns
        by_lc = pd.DataFrame(scoreboard['by_lifecycle'])
        if len(by_lc) > 0:
            reliable_lc = by_lc[by_lc['is_reliable']]
            if len(reliable_lc) > 0:
                best_lc = reliable_lc.loc[reliable_lc['success_rate'].idxmax()]
                insights.append({
                    'title': 'Lifecycle Effectiveness',
                    'text': f"Decisions targeting **{best_lc['lifecycle_stage']}** players show the "
                           f"highest success rate ({best_lc['success_rate']:.1%}). Consider focusing "
                           f"decision volume on this segment.",
                    'metric_refs': [f"success_rate[{best_lc['lifecycle_stage']}]={best_lc['success_rate']:.3f}"]
                })

        # Insight 4: Anomalies summary
        if len(anomalies) > 0:
            high_anomalies = [a for a in anomalies if a.get('severity') == 'high']
            if high_anomalies:
                a = high_anomalies[0]
                insights.append({
                    'title': 'Anomaly Alert',
                    'text': f"Significant {a['direction']} detected in **{a['metric']}** "
                           f"(current: {a['current_value']:.1%}, historical avg: {a['historical_mean']:.1%}, "
                           f"z-score: {a['z_score']}). Investigate potential causes.",
                    'metric_refs': [f"{a['metric']}_current={a['current_value']:.3f}",
                                   f"{a['metric']}_historical={a['historical_mean']:.3f}"]
                })

        # Render insights
        for insight in insights:
            st.markdown(f"""
            <div class="insight-box">
                <strong>{insight['title']}</strong><br>
                {insight['text']}<br>
                <small style="color: #6b7280;">References: {', '.join(insight['metric_refs'])}</small>
            </div>
            """, unsafe_allow_html=True)

        if not insights:
            st.info("No significant patterns detected with current filters.")


def render_export(engine: AnalyticsEngine, time_window: int):
    """Render export functionality."""

    st.subheader("Export Data")

    export_type = st.selectbox(
        "Select export type",
        ["Scoreboard Summary", "Decision Type Metrics", "Lifecycle Metrics", "Cohort Comparison", "Anomalies"]
    )

    if export_type == "Scoreboard Summary":
        scoreboard = engine.compute_scoreboard(time_window)
        export_data = pd.DataFrame([scoreboard['overall']])
    elif export_type == "Decision Type Metrics":
        export_data = engine.aggregate_metrics(['decision_type'], time_window)
    elif export_type == "Lifecycle Metrics":
        export_data = engine.aggregate_metrics(['lifecycle_stage'], time_window)
    elif export_type == "Cohort Comparison":
        export_data = engine.aggregate_metrics(['game_id', 'lifecycle_stage', 'decision_type'], time_window)
    else:
        anomalies = engine.detect_anomalies()
        export_data = pd.DataFrame(anomalies)

    st.dataframe(export_data, use_container_width=True)

    # Download buttons
    col1, col2 = st.columns(2)

    with col1:
        csv = export_data.to_csv(index=False)
        st.download_button(
            "Download CSV",
            csv,
            file_name=f"blindspot2_{export_type.lower().replace(' ', '_')}.csv",
            mime="text/csv"
        )

    with col2:
        md = f"# Blind Spot 2 Export: {export_type}\n\n"
        md += f"Time Window: Last {time_window} days\n\n"
        md += export_data.to_markdown(index=False)

        st.download_button(
            "Download Markdown",
            md,
            file_name=f"blindspot2_{export_type.lower().replace(' ', '_')}.md",
            mime="text/markdown"
        )


def main():
    """Main application entry point."""

    # Header
    st.markdown('<p class="main-header">Blind Spot 2</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Insight & Understanding Layer — What is working, for whom, and why?</p>',
               unsafe_allow_html=True)

    # Load data
    df = load_data()

    if df is None:
        st.error("No data found. Please run the data generator first:")
        st.code("cd blindspot2 && python -m data_gen.generator")
        return

    engine = AnalyticsEngine(df)

    # Sidebar filters
    st.sidebar.header("Filters")

    # Time window
    time_window = st.sidebar.selectbox(
        "Time Window",
        [7, 30, 90, None],
        index=2,
        format_func=lambda x: f"Last {x} days" if x else "All time"
    )

    # Game filter
    games = ['All'] + sorted(df['game_id'].unique().tolist())
    selected_game = st.sidebar.selectbox("Game", games)

    if selected_game != 'All':
        filtered_df = df[df['game_id'] == selected_game]
        engine = AnalyticsEngine(filtered_df)
    else:
        selected_game = df['game_id'].iloc[0]  # Default for peer comparison

    # Genre filter
    genres = ['All'] + sorted(df['genre'].unique().tolist())
    selected_genre = st.sidebar.selectbox("Genre", genres)

    if selected_genre != 'All':
        filtered_df = df[df['genre'] == selected_genre]
        engine = AnalyticsEngine(filtered_df)

    # Lifecycle filter
    lifecycles = ['All'] + sorted(df['lifecycle_stage'].unique().tolist())
    selected_lifecycle = st.sidebar.selectbox("Lifecycle Stage", lifecycles)

    if selected_lifecycle != 'All':
        filtered_df = df[df['lifecycle_stage'] == selected_lifecycle]
        engine = AnalyticsEngine(filtered_df)

    # Decision type filter
    decision_types = ['All'] + sorted(df['decision_type'].unique().tolist())
    selected_dt = st.sidebar.selectbox("Decision Type", decision_types)

    if selected_dt != 'All':
        filtered_df = df[df['decision_type'] == selected_dt]
        engine = AnalyticsEngine(filtered_df)

    # Sidebar info
    st.sidebar.divider()
    st.sidebar.caption(f"Total records: {len(engine.df):,}")
    st.sidebar.caption(f"Min sample size: {MIN_SAMPLE_SIZE}")

    # Main tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Scoreboard",
        "Cohort Comparisons",
        "Anomalies",
        "Insights",
        "Export"
    ])

    with tab1:
        render_scoreboard(engine, time_window)

    with tab2:
        render_comparisons(engine, time_window, selected_game)

    with tab3:
        render_anomalies(engine)

    with tab4:
        render_insights(engine, time_window)

    with tab5:
        render_export(engine, time_window)


if __name__ == "__main__":
    main()
