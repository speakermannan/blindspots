"""
AI Insights Module for Blind Spot 2

Phase 2: Pattern discovery, anomaly detection, and narrative synthesis.
AI is fed ONLY deterministic computed tables, not raw sensitive data.
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
import os

# Optional OpenAI integration
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


@dataclass
class Pattern:
    """A discovered pattern in the data."""
    pattern_type: str
    description: str
    cohorts: List[str]
    metrics: Dict[str, float]
    confidence: str  # "high", "medium", "low"
    actionable: bool


@dataclass
class Anomaly:
    """An anomaly detection result."""
    metric: str
    cohort: Optional[str]
    current_value: float
    expected_value: float
    deviation: float
    severity: str
    timestamp: str


@dataclass
class Narrative:
    """AI-generated narrative with citations."""
    summary: str
    key_findings: List[str]
    metric_citations: List[str]
    confidence_statement: str


class PatternDiscovery:
    """
    Discover patterns in aggregated metrics using clustering.

    Input: Aggregated deterministic tables (not raw data)
    Output: Clusters and pattern descriptions
    """

    def __init__(self, min_cluster_size: int = 3):
        self.min_cluster_size = min_cluster_size
        self.scaler = StandardScaler()

    def cluster_cohorts(self,
                       metrics_df: pd.DataFrame,
                       id_column: str,
                       feature_columns: List[str],
                       n_clusters: int = 4) -> Tuple[pd.DataFrame, List[Pattern]]:
        """
        Cluster cohorts by their response patterns.

        Args:
            metrics_df: Aggregated metrics DataFrame
            id_column: Column identifying each cohort
            feature_columns: Columns to use for clustering
            n_clusters: Number of clusters to find

        Returns:
            DataFrame with cluster assignments, list of discovered patterns
        """
        # Filter to rows with all required features
        df = metrics_df.dropna(subset=feature_columns).copy()

        if len(df) < n_clusters * self.min_cluster_size:
            return df, []

        # Scale features
        X = self.scaler.fit_transform(df[feature_columns])

        # Cluster
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        df['cluster'] = kmeans.fit_predict(X)

        # Analyze clusters to find patterns
        patterns = self._analyze_clusters(df, id_column, feature_columns)

        return df, patterns

    def _analyze_clusters(self,
                         df: pd.DataFrame,
                         id_column: str,
                         feature_columns: List[str]) -> List[Pattern]:
        """Analyze clusters to identify meaningful patterns."""
        patterns = []

        cluster_stats = df.groupby('cluster')[feature_columns].mean()

        for cluster_id in df['cluster'].unique():
            cluster_data = df[df['cluster'] == cluster_id]

            if len(cluster_data) < self.min_cluster_size:
                continue

            # Identify cluster characteristics
            cluster_means = cluster_stats.loc[cluster_id]
            overall_means = df[feature_columns].mean()

            # Find distinguishing features
            deviations = (cluster_means - overall_means) / overall_means.replace(0, 1)
            top_deviations = deviations.abs().nlargest(2)

            # Determine pattern type based on key metrics
            pattern_type = self._classify_pattern(cluster_means, overall_means, feature_columns)

            # Generate description
            description = self._generate_pattern_description(
                pattern_type, cluster_means, overall_means, top_deviations
            )

            patterns.append(Pattern(
                pattern_type=pattern_type,
                description=description,
                cohorts=cluster_data[id_column].tolist(),
                metrics={col: round(cluster_means[col], 4) for col in feature_columns},
                confidence="high" if len(cluster_data) >= 10 else "medium",
                actionable=True
            ))

        return patterns

    def _classify_pattern(self,
                         cluster_means: pd.Series,
                         overall_means: pd.Series,
                         feature_columns: List[str]) -> str:
        """Classify the pattern type based on metric relationships."""

        success_col = [c for c in feature_columns if 'success' in c.lower()]
        retention_cols = [c for c in feature_columns if 'retention' in c.lower()]

        if success_col and retention_cols:
            success_delta = cluster_means[success_col[0]] - overall_means[success_col[0]]
            ret_delta = cluster_means[retention_cols[0]] - overall_means[retention_cols[0]]

            if success_delta > 0.05 and ret_delta < -0.05:
                return "short_term_boost"
            elif success_delta > 0.05 and ret_delta > 0.05:
                return "high_performer"
            elif success_delta < -0.05 and ret_delta > 0.05:
                return "low_conversion_loyal"
            elif success_delta < -0.05 and ret_delta < -0.05:
                return "underperformer"

        return "mixed"

    def _generate_pattern_description(self,
                                      pattern_type: str,
                                      cluster_means: pd.Series,
                                      overall_means: pd.Series,
                                      top_deviations: pd.Series) -> str:
        """Generate human-readable pattern description."""

        descriptions = {
            "short_term_boost": "High immediate success but lower long-term retention. "
                               "May indicate discount dependency or unsustainable offers.",
            "high_performer": "Above-average success and retention. "
                             "These cohorts respond well to current strategies.",
            "low_conversion_loyal": "Lower conversion but higher retention. "
                                   "Consider different offer types rather than aggressive discounts.",
            "underperformer": "Below-average on both success and retention. "
                             "May need strategy review or different targeting criteria.",
            "mixed": "Mixed performance across metrics."
        }

        base_desc = descriptions.get(pattern_type, "Distinct performance pattern.")

        # Add specific metric mentions
        for metric, deviation in top_deviations.items():
            direction = "higher" if deviation > 0 else "lower"
            pct = abs(deviation) * 100
            base_desc += f" {metric} is {pct:.0f}% {direction} than average."

        return base_desc


class EnhancedAnomalyDetector:
    """
    Enhanced anomaly detection for Phase 2.

    Builds on deterministic anomaly detection with more sophisticated methods.
    """

    def __init__(self, sensitivity: float = 2.0):
        self.sensitivity = sensitivity

    def detect_trend_anomalies(self,
                              weekly_df: pd.DataFrame,
                              metric_col: str) -> List[Anomaly]:
        """
        Detect anomalies in time series trends.

        Uses rolling statistics and trend analysis.
        """
        anomalies = []

        if len(weekly_df) < 5:
            return anomalies

        df = weekly_df.sort_values('week_start').copy()

        # Calculate rolling statistics
        df['rolling_mean'] = df[metric_col].rolling(window=4, min_periods=2).mean()
        df['rolling_std'] = df[metric_col].rolling(window=4, min_periods=2).std()

        # Calculate z-scores
        df['z_score'] = (df[metric_col] - df['rolling_mean']) / df['rolling_std'].replace(0, 1)

        # Find anomalies
        anomaly_mask = df['z_score'].abs() > self.sensitivity

        for idx, row in df[anomaly_mask].iterrows():
            severity = "high" if abs(row['z_score']) > 3 else "medium"

            anomalies.append(Anomaly(
                metric=metric_col,
                cohort=None,
                current_value=round(row[metric_col], 4),
                expected_value=round(row['rolling_mean'], 4),
                deviation=round(row['z_score'], 2),
                severity=severity,
                timestamp=str(row['week_start'])
            ))

        return anomalies

    def detect_cohort_shifts(self,
                            current_metrics: pd.DataFrame,
                            historical_metrics: pd.DataFrame,
                            id_column: str,
                            metric_column: str) -> List[Anomaly]:
        """
        Detect significant shifts in cohort performance.
        """
        anomalies = []

        merged = current_metrics.merge(
            historical_metrics,
            on=id_column,
            suffixes=('_current', '_historical')
        )

        current_col = f"{metric_column}_current"
        hist_col = f"{metric_column}_historical"

        if current_col not in merged.columns or hist_col not in merged.columns:
            return anomalies

        merged['delta'] = merged[current_col] - merged[hist_col]
        merged['pct_change'] = merged['delta'] / merged[hist_col].replace(0, 1)

        # Flag significant changes (>20% change)
        significant = merged[merged['pct_change'].abs() > 0.2]

        for _, row in significant.iterrows():
            severity = "high" if abs(row['pct_change']) > 0.3 else "medium"

            anomalies.append(Anomaly(
                metric=metric_column,
                cohort=row[id_column],
                current_value=round(row[current_col], 4),
                expected_value=round(row[hist_col], 4),
                deviation=round(row['pct_change'] * 100, 1),
                severity=severity,
                timestamp="current_vs_historical"
            ))

        return anomalies


class NarrativeSynthesizer:
    """
    Generate grounded executive summaries from deterministic metrics.

    Key principles:
    - Must cite underlying computed metrics
    - Must not hallucinate or claim causality
    - Use cautious language ("correlates with", "appears to")
    """

    def __init__(self, use_llm: bool = False, api_key: Optional[str] = None):
        """
        Initialize synthesizer.

        Args:
            use_llm: Whether to use LLM for narrative generation
            api_key: OpenAI API key (optional, will use env var if not provided)
        """
        self.use_llm = use_llm and OPENAI_AVAILABLE
        self.client = None

        if self.use_llm:
            key = api_key or os.getenv('OPENAI_API_KEY')
            if key:
                self.client = OpenAI(api_key=key)
            else:
                self.use_llm = False

    def generate_executive_summary(self,
                                   scoreboard: Dict,
                                   patterns: List[Pattern],
                                   anomalies: List[Anomaly]) -> Narrative:
        """
        Generate an executive summary from deterministic inputs.

        Returns a Narrative with citations back to source metrics.
        """
        if self.use_llm and self.client:
            return self._generate_llm_narrative(scoreboard, patterns, anomalies)
        else:
            return self._generate_template_narrative(scoreboard, patterns, anomalies)

    def _generate_template_narrative(self,
                                    scoreboard: Dict,
                                    patterns: List[Pattern],
                                    anomalies: List[Anomaly]) -> Narrative:
        """Generate narrative using templates (no LLM)."""

        overall = scoreboard.get('overall', {})
        by_dt = scoreboard.get('by_decision_type', [])

        # Build summary
        summary_parts = []

        # Overall performance
        total_decisions = overall.get('total_decisions', 0)
        success_rate = overall.get('success_rate', {}).get('value', 0)
        ret_7d = overall.get('retention_7d', {}).get('value', 0)

        summary_parts.append(
            f"Analysis of {total_decisions:,} decisions shows an overall success rate of "
            f"{success_rate:.1%} with 7-day retention at {ret_7d:.1%}."
        )

        # Key findings
        key_findings = []

        # Decision type insights
        if by_dt:
            dt_df = pd.DataFrame(by_dt)
            if 'success_rate' in dt_df.columns:
                best_dt = dt_df.loc[dt_df['success_rate'].idxmax()]
                key_findings.append(
                    f"{best_dt['decision_type']} appears to be the most effective decision type "
                    f"with {best_dt['success_rate']:.1%} success rate."
                )

        # Pattern insights
        for pattern in patterns[:2]:
            key_findings.append(
                f"Identified '{pattern.pattern_type}' pattern: {pattern.description}"
            )

        # Anomaly insights
        high_anomalies = [a for a in anomalies if a.severity == 'high']
        if high_anomalies:
            a = high_anomalies[0]
            direction = "increase" if a.deviation > 0 else "decrease"
            key_findings.append(
                f"Anomaly detected: {a.metric} shows significant {direction} "
                f"(current: {a.current_value:.1%}, expected: {a.expected_value:.1%})."
            )

        # Metric citations
        citations = [
            f"total_decisions={total_decisions}",
            f"overall_success_rate={success_rate:.4f}",
            f"overall_retention_7d={ret_7d:.4f}"
        ]

        for dt in by_dt:
            citations.append(f"success_rate[{dt['decision_type']}]={dt['success_rate']:.4f}")

        # Confidence statement
        sample_size = overall.get('success_rate', {}).get('sample_size', 0)
        if sample_size >= 1000:
            confidence = "High confidence based on large sample size."
        elif sample_size >= 100:
            confidence = "Moderate confidence; larger sample would strengthen conclusions."
        else:
            confidence = "Low confidence due to limited sample size. Interpret with caution."

        return Narrative(
            summary=" ".join(summary_parts),
            key_findings=key_findings,
            metric_citations=citations,
            confidence_statement=confidence
        )

    def _generate_llm_narrative(self,
                               scoreboard: Dict,
                               patterns: List[Pattern],
                               anomalies: List[Anomaly]) -> Narrative:
        """Generate narrative using LLM with strict grounding."""

        # Prepare context (only aggregated metrics, no raw data)
        context = self._prepare_llm_context(scoreboard, patterns, anomalies)

        prompt = f"""You are an analytics narrator for a gaming monetization platform.
Generate a brief executive summary based ONLY on the following computed metrics.

STRICT RULES:
1. Only reference numbers that appear in the metrics below
2. Use cautious language: "correlates with", "appears to", "suggests"
3. Never claim causality
4. Never make up numbers
5. Keep it concise (3-4 sentences max)

METRICS:
{context}

Generate a summary with:
1. One sentence on overall performance
2. One key insight about decision types or cohorts
3. One actionable observation (if patterns support it)
"""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=300,
                temperature=0.3
            )

            summary = response.choices[0].message.content

            # Extract template narrative for citations
            template_narrative = self._generate_template_narrative(scoreboard, patterns, anomalies)

            return Narrative(
                summary=summary,
                key_findings=template_narrative.key_findings,
                metric_citations=template_narrative.metric_citations,
                confidence_statement=template_narrative.confidence_statement
            )

        except Exception as e:
            # Fallback to template
            return self._generate_template_narrative(scoreboard, patterns, anomalies)

    def _prepare_llm_context(self,
                            scoreboard: Dict,
                            patterns: List[Pattern],
                            anomalies: List[Anomaly]) -> str:
        """Prepare safe context for LLM (only aggregated metrics)."""

        lines = []

        # Overall metrics
        overall = scoreboard.get('overall', {})
        lines.append(f"Total decisions: {overall.get('total_decisions', 0):,}")
        lines.append(f"Success rate: {overall.get('success_rate', {}).get('value', 0):.1%}")
        lines.append(f"7-day retention: {overall.get('retention_7d', {}).get('value', 0):.1%}")
        lines.append(f"30-day retention: {overall.get('retention_30d', {}).get('value', 0):.1%}")

        # By decision type
        lines.append("\nBy Decision Type:")
        for dt in scoreboard.get('by_decision_type', []):
            lines.append(f"  {dt['decision_type']}: {dt['success_rate']:.1%} success, "
                        f"{dt.get('retention_30d_rate', 0):.1%} 30d retention "
                        f"({dt['decision_volume']} decisions)")

        # Patterns
        if patterns:
            lines.append("\nDiscovered Patterns:")
            for p in patterns[:3]:
                lines.append(f"  {p.pattern_type}: {p.description[:100]}")

        # Anomalies
        high_anomalies = [a for a in anomalies if a.severity == 'high']
        if high_anomalies:
            lines.append("\nHigh-Severity Anomalies:")
            for a in high_anomalies[:3]:
                lines.append(f"  {a.metric}: {a.current_value:.1%} (expected {a.expected_value:.1%})")

        return "\n".join(lines)


class AIInsightsEngine:
    """
    Main AI insights engine combining all Phase 2 components.
    """

    def __init__(self, use_llm: bool = False, api_key: Optional[str] = None):
        self.pattern_discovery = PatternDiscovery()
        self.anomaly_detector = EnhancedAnomalyDetector()
        self.narrative_synthesizer = NarrativeSynthesizer(use_llm=use_llm, api_key=api_key)

    def analyze(self,
               metrics_df: pd.DataFrame,
               scoreboard: Dict,
               weekly_trends: pd.DataFrame,
               id_column: str = 'game_id') -> Dict:
        """
        Run full AI analysis pipeline.

        Args:
            metrics_df: Aggregated metrics by cohort
            scoreboard: Computed scoreboard from analytics engine
            weekly_trends: Weekly trend data
            id_column: Column identifying cohorts

        Returns:
            Dictionary with patterns, anomalies, and narrative
        """

        # Feature columns for clustering
        feature_cols = ['success_rate', 'retention_7d_rate', 'retention_30d_rate']
        available_cols = [c for c in feature_cols if c in metrics_df.columns]

        # Pattern discovery
        clustered_df, patterns = self.pattern_discovery.cluster_cohorts(
            metrics_df, id_column, available_cols, n_clusters=4
        )

        # Anomaly detection
        anomalies = []
        for metric in ['success_rate', 'retention_7d']:
            if metric in weekly_trends.columns:
                metric_anomalies = self.anomaly_detector.detect_trend_anomalies(
                    weekly_trends, metric
                )
                anomalies.extend(metric_anomalies)

        # Narrative synthesis
        narrative = self.narrative_synthesizer.generate_executive_summary(
            scoreboard, patterns, anomalies
        )

        return {
            'patterns': [
                {
                    'type': p.pattern_type,
                    'description': p.description,
                    'cohorts': p.cohorts,
                    'metrics': p.metrics,
                    'confidence': p.confidence
                }
                for p in patterns
            ],
            'anomalies': [
                {
                    'metric': a.metric,
                    'cohort': a.cohort,
                    'current': a.current_value,
                    'expected': a.expected_value,
                    'deviation': a.deviation,
                    'severity': a.severity
                }
                for a in anomalies
            ],
            'narrative': {
                'summary': narrative.summary,
                'key_findings': narrative.key_findings,
                'citations': narrative.metric_citations,
                'confidence': narrative.confidence_statement
            },
            'clustered_data': clustered_df.to_dict('records') if not clustered_df.empty else []
        }


if __name__ == "__main__":
    # Demo usage
    print("AI Insights Module loaded successfully")
    print(f"OpenAI available: {OPENAI_AVAILABLE}")
