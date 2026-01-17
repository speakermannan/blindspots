"""
Deterministic Analytics Engine for Blind Spot 2

Phase 1: Aggregation, baselines, guardrails, and scoreboard metrics.
All computations are reproducible and auditable.
"""

import pandas as pd
import numpy as np
from scipy import stats
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta


# Guardrail constants
MIN_SAMPLE_SIZE = 30  # Minimum n before reporting conclusions
CONFIDENCE_LEVEL = 0.95


@dataclass
class MetricResult:
    """Container for a metric with uncertainty bounds."""
    value: float
    ci_lower: float
    ci_upper: float
    sample_size: int
    is_reliable: bool  # True if sample_size >= MIN_SAMPLE_SIZE

    def to_dict(self) -> dict:
        return {
            "value": self.value,
            "ci_lower": self.ci_lower,
            "ci_upper": self.ci_upper,
            "sample_size": self.sample_size,
            "is_reliable": self.is_reliable
        }


def wilson_confidence_interval(successes: int, n: int, confidence: float = 0.95) -> Tuple[float, float]:
    """
    Wilson score interval for binomial proportions.
    More accurate than normal approximation, especially for small samples.
    """
    if n == 0:
        return (0.0, 0.0)

    z = stats.norm.ppf(1 - (1 - confidence) / 2)
    p = successes / n

    denominator = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denominator
    spread = z * np.sqrt((p * (1 - p) + z**2 / (4 * n)) / n) / denominator

    return (max(0, center - spread), min(1, center + spread))


def compute_rate_metric(series: pd.Series) -> MetricResult:
    """Compute a rate metric (success rate, retention) with confidence interval."""
    n = len(series)
    if n == 0:
        return MetricResult(0.0, 0.0, 0.0, 0, False)

    successes = series.sum()
    rate = successes / n
    ci_lower, ci_upper = wilson_confidence_interval(successes, n, CONFIDENCE_LEVEL)

    return MetricResult(
        value=round(rate, 4),
        ci_lower=round(ci_lower, 4),
        ci_upper=round(ci_upper, 4),
        sample_size=n,
        is_reliable=n >= MIN_SAMPLE_SIZE
    )


def compute_mean_metric(series: pd.Series) -> MetricResult:
    """Compute a mean metric with confidence interval."""
    n = len(series)
    if n == 0:
        return MetricResult(0.0, 0.0, 0.0, 0, False)

    mean = series.mean()
    if n < 2:
        return MetricResult(round(mean, 4), round(mean, 4), round(mean, 4), n, False)

    sem = stats.sem(series)
    ci = stats.t.interval(CONFIDENCE_LEVEL, n - 1, loc=mean, scale=sem)

    return MetricResult(
        value=round(mean, 4),
        ci_lower=round(ci[0], 4),
        ci_upper=round(ci[1], 4),
        sample_size=n,
        is_reliable=n >= MIN_SAMPLE_SIZE
    )


class AnalyticsEngine:
    """
    Deterministic analytics engine for Blind Spot 2.

    Responsibilities:
    - Aggregate metrics by various dimensions
    - Compute peer group baselines
    - Compute historical baselines (week-over-week)
    - Enforce guardrails (min sample size, CIs)
    - Generate scoreboard data
    """

    def __init__(self, decisions_df: pd.DataFrame):
        """Initialize with decisions dataframe."""
        self.df = decisions_df.copy()
        self._prepare_data()

    def _prepare_data(self):
        """Prepare data for analysis."""
        # Ensure timestamp is datetime
        if 'timestamp' in self.df.columns:
            self.df['timestamp'] = pd.to_datetime(self.df['timestamp'])
            self.df['date'] = self.df['timestamp'].dt.date
            self.df['week_start'] = self.df['timestamp'].dt.to_period('W').dt.start_time

    def get_time_filtered_data(self, days: Optional[int] = None) -> pd.DataFrame:
        """Filter data to last N days."""
        if days is None:
            return self.df

        max_date = self.df['timestamp'].max()
        cutoff = max_date - timedelta(days=days)
        return self.df[self.df['timestamp'] >= cutoff]

    def aggregate_metrics(self,
                         group_by: List[str],
                         time_window: Optional[int] = None) -> pd.DataFrame:
        """
        Aggregate core metrics by specified dimensions.

        Returns DataFrame with:
        - decision_volume
        - success_rate (with CI)
        - avg_predicted_success
        - retention_7d_rate (with CI)
        - retention_30d_rate (with CI)
        """
        df = self.get_time_filtered_data(time_window)

        if len(df) == 0:
            return pd.DataFrame()

        results = []

        for name, group in df.groupby(group_by, dropna=False):
            if isinstance(name, tuple):
                row = dict(zip(group_by, name))
            else:
                row = {group_by[0]: name}

            # Decision volume
            row['decision_volume'] = len(group)

            # Success rate
            success_metric = compute_rate_metric(group['success'])
            row['success_rate'] = success_metric.value
            row['success_rate_ci_lower'] = success_metric.ci_lower
            row['success_rate_ci_upper'] = success_metric.ci_upper
            row['success_rate_reliable'] = success_metric.is_reliable

            # Average predicted success (if available)
            if 'success_probability' in group.columns:
                pred_metric = compute_mean_metric(group['success_probability'])
                row['avg_predicted_success'] = pred_metric.value
            else:
                row['avg_predicted_success'] = None

            # Retention 7d
            if 'active_7d' in group.columns:
                ret7_metric = compute_rate_metric(group['active_7d'])
                row['retention_7d_rate'] = ret7_metric.value
                row['retention_7d_ci_lower'] = ret7_metric.ci_lower
                row['retention_7d_ci_upper'] = ret7_metric.ci_upper

            # Retention 30d
            if 'active_30d' in group.columns:
                ret30_metric = compute_rate_metric(group['active_30d'])
                row['retention_30d_rate'] = ret30_metric.value
                row['retention_30d_ci_lower'] = ret30_metric.ci_lower
                row['retention_30d_ci_upper'] = ret30_metric.ci_upper

            row['sample_size'] = len(group)
            row['is_reliable'] = len(group) >= MIN_SAMPLE_SIZE

            results.append(row)

        return pd.DataFrame(results)

    def compute_scoreboard(self, time_window: Optional[int] = None) -> Dict:
        """
        Compute the main scoreboard view.

        Returns a dictionary with:
        - overall_metrics: global aggregates
        - by_game: per-game breakdown
        - by_decision_type: per-decision-type breakdown
        - by_lifecycle: per-lifecycle-stage breakdown
        - top_performers: best performing cohorts
        - bottom_performers: worst performing cohorts
        """
        df = self.get_time_filtered_data(time_window)

        scoreboard = {}

        # Overall metrics
        overall = {
            'total_decisions': len(df),
            'unique_players': df['player_id'].nunique() if 'player_id' in df.columns else 0,
            'unique_games': df['game_id'].nunique() if 'game_id' in df.columns else 0,
        }

        success_metric = compute_rate_metric(df['success'])
        overall['success_rate'] = success_metric.to_dict()

        if 'active_7d' in df.columns:
            ret7_metric = compute_rate_metric(df['active_7d'])
            overall['retention_7d'] = ret7_metric.to_dict()

        if 'active_30d' in df.columns:
            ret30_metric = compute_rate_metric(df['active_30d'])
            overall['retention_30d'] = ret30_metric.to_dict()

        scoreboard['overall'] = overall

        # By game
        scoreboard['by_game'] = self.aggregate_metrics(['game_id'], time_window).to_dict('records')

        # By decision type
        scoreboard['by_decision_type'] = self.aggregate_metrics(['decision_type'], time_window).to_dict('records')

        # By lifecycle stage
        scoreboard['by_lifecycle'] = self.aggregate_metrics(['lifecycle_stage'], time_window).to_dict('records')

        # By genre
        scoreboard['by_genre'] = self.aggregate_metrics(['genre'], time_window).to_dict('records')

        # Top/bottom performers (by success rate, min sample size)
        cohort_metrics = self.aggregate_metrics(['game_id', 'lifecycle_stage', 'decision_type'], time_window)
        reliable = cohort_metrics[cohort_metrics['is_reliable']]

        if len(reliable) > 0:
            top = reliable.nlargest(5, 'success_rate')[['game_id', 'lifecycle_stage', 'decision_type',
                                                         'success_rate', 'decision_volume']]
            bottom = reliable.nsmallest(5, 'success_rate')[['game_id', 'lifecycle_stage', 'decision_type',
                                                             'success_rate', 'decision_volume']]
            scoreboard['top_performers'] = top.to_dict('records')
            scoreboard['bottom_performers'] = bottom.to_dict('records')
        else:
            scoreboard['top_performers'] = []
            scoreboard['bottom_performers'] = []

        return scoreboard

    def compute_peer_baseline(self,
                             target_game: str,
                             time_window: Optional[int] = None) -> Dict:
        """
        Compare a game against its peer group (same genre).

        Returns comparison metrics with deltas.
        """
        df = self.get_time_filtered_data(time_window)

        target_data = df[df['game_id'] == target_game]
        if len(target_data) == 0:
            return {'error': 'No data for target game'}

        target_genre = target_data['genre'].iloc[0]
        peer_data = df[(df['genre'] == target_genre) & (df['game_id'] != target_game)]

        if len(peer_data) < MIN_SAMPLE_SIZE:
            peer_reliable = False
        else:
            peer_reliable = True

        # Compute metrics
        target_success = compute_rate_metric(target_data['success'])
        peer_success = compute_rate_metric(peer_data['success'])

        target_ret7 = compute_rate_metric(target_data['active_7d']) if 'active_7d' in target_data.columns else None
        peer_ret7 = compute_rate_metric(peer_data['active_7d']) if 'active_7d' in peer_data.columns else None

        comparison = {
            'target_game': target_game,
            'target_genre': target_genre,
            'target_volume': len(target_data),
            'peer_volume': len(peer_data),
            'peer_reliable': peer_reliable,
            'success_rate': {
                'target': target_success.to_dict(),
                'peer': peer_success.to_dict(),
                'delta': round(target_success.value - peer_success.value, 4) if peer_reliable else None,
                'delta_pct': round((target_success.value - peer_success.value) / peer_success.value * 100, 1)
                            if peer_reliable and peer_success.value > 0 else None
            }
        }

        if target_ret7 and peer_ret7:
            comparison['retention_7d'] = {
                'target': target_ret7.to_dict(),
                'peer': peer_ret7.to_dict(),
                'delta': round(target_ret7.value - peer_ret7.value, 4) if peer_reliable else None
            }

        return comparison

    def compute_historical_baseline(self,
                                   current_weeks: int = 1,
                                   comparison_weeks: int = 1) -> Dict:
        """
        Compare recent performance against historical baseline.

        Args:
            current_weeks: Number of recent weeks to analyze
            comparison_weeks: Number of prior weeks for baseline

        Returns comparison with week-over-week deltas.
        """
        df = self.df.copy()
        max_date = df['timestamp'].max()

        current_start = max_date - timedelta(weeks=current_weeks)
        comparison_end = current_start
        comparison_start = comparison_end - timedelta(weeks=comparison_weeks)

        current_data = df[df['timestamp'] >= current_start]
        comparison_data = df[(df['timestamp'] >= comparison_start) & (df['timestamp'] < comparison_end)]

        if len(comparison_data) < MIN_SAMPLE_SIZE:
            comparison_reliable = False
        else:
            comparison_reliable = True

        current_success = compute_rate_metric(current_data['success'])
        comparison_success = compute_rate_metric(comparison_data['success'])

        current_ret7 = compute_rate_metric(current_data['active_7d'])
        comparison_ret7 = compute_rate_metric(comparison_data['active_7d'])

        return {
            'current_period': {
                'start': current_start.strftime('%Y-%m-%d'),
                'end': max_date.strftime('%Y-%m-%d'),
                'volume': len(current_data)
            },
            'comparison_period': {
                'start': comparison_start.strftime('%Y-%m-%d'),
                'end': comparison_end.strftime('%Y-%m-%d'),
                'volume': len(comparison_data)
            },
            'comparison_reliable': comparison_reliable,
            'success_rate': {
                'current': current_success.to_dict(),
                'comparison': comparison_success.to_dict(),
                'delta': round(current_success.value - comparison_success.value, 4) if comparison_reliable else None,
                'delta_pct': round((current_success.value - comparison_success.value) /
                                  comparison_success.value * 100, 1)
                            if comparison_reliable and comparison_success.value > 0 else None
            },
            'retention_7d': {
                'current': current_ret7.to_dict(),
                'comparison': comparison_ret7.to_dict(),
                'delta': round(current_ret7.value - comparison_ret7.value, 4) if comparison_reliable else None
            }
        }

    def compute_cohort_comparison(self,
                                 dimension: str,
                                 time_window: Optional[int] = None) -> pd.DataFrame:
        """
        Compare all values of a dimension against the overall baseline.

        Useful for identifying which cohorts outperform/underperform.
        """
        df = self.get_time_filtered_data(time_window)

        # Overall baseline
        overall_success = compute_rate_metric(df['success'])
        overall_ret7 = compute_rate_metric(df['active_7d'])
        overall_ret30 = compute_rate_metric(df['active_30d'])

        # Per-cohort metrics
        cohort_metrics = self.aggregate_metrics([dimension], time_window)

        # Add deltas vs baseline
        cohort_metrics['success_rate_delta'] = cohort_metrics['success_rate'] - overall_success.value
        cohort_metrics['retention_7d_delta'] = cohort_metrics['retention_7d_rate'] - overall_ret7.value
        cohort_metrics['retention_30d_delta'] = cohort_metrics['retention_30d_rate'] - overall_ret30.value

        # Sort by success rate delta
        cohort_metrics = cohort_metrics.sort_values('success_rate_delta', ascending=False)

        return cohort_metrics

    def get_weekly_trends(self, metric: str = 'success') -> pd.DataFrame:
        """Get weekly trend data for a metric."""
        df = self.df.copy()

        if metric == 'success':
            weekly = df.groupby('week_start').agg(
                volume=('success', 'count'),
                success_rate=('success', 'mean'),
                retention_7d=('active_7d', 'mean'),
                retention_30d=('active_30d', 'mean')
            ).reset_index()
        else:
            weekly = df.groupby('week_start')[metric].agg(['count', 'mean']).reset_index()

        weekly['week_start'] = pd.to_datetime(weekly['week_start'])
        return weekly.sort_values('week_start')

    def detect_anomalies(self,
                        threshold_std: float = 2.0,
                        min_history: int = 4) -> List[Dict]:
        """
        Detect anomalies using simple statistical thresholds.

        Flags metrics that deviate more than threshold_std standard deviations
        from the historical mean.
        """
        weekly = self.get_weekly_trends()

        if len(weekly) < min_history:
            return []

        anomalies = []

        # Check last week against history
        history = weekly.iloc[:-1]
        current = weekly.iloc[-1]

        for metric in ['success_rate', 'retention_7d', 'retention_30d']:
            if metric not in history.columns:
                continue

            hist_mean = history[metric].mean()
            hist_std = history[metric].std()

            if hist_std == 0:
                continue

            z_score = (current[metric] - hist_mean) / hist_std

            if abs(z_score) > threshold_std:
                anomalies.append({
                    'metric': metric,
                    'current_value': round(current[metric], 4),
                    'historical_mean': round(hist_mean, 4),
                    'historical_std': round(hist_std, 4),
                    'z_score': round(z_score, 2),
                    'direction': 'increase' if z_score > 0 else 'decrease',
                    'severity': 'high' if abs(z_score) > 3 else 'medium',
                    'week': current['week_start'].strftime('%Y-%m-%d')
                })

        # Also check by cohort for sudden changes
        for dimension in ['game_id', 'decision_type', 'lifecycle_stage']:
            cohort_anomalies = self._detect_cohort_anomalies(dimension, threshold_std, min_history)
            anomalies.extend(cohort_anomalies)

        return anomalies

    def _detect_cohort_anomalies(self,
                                dimension: str,
                                threshold_std: float,
                                min_history: int) -> List[Dict]:
        """Detect anomalies within a specific dimension's cohorts."""
        df = self.df.copy()
        anomalies = []

        for cohort_value in df[dimension].unique():
            cohort_data = df[df[dimension] == cohort_value]

            weekly = cohort_data.groupby('week_start').agg(
                success_rate=('success', 'mean'),
                volume=('success', 'count')
            ).reset_index()

            if len(weekly) < min_history:
                continue

            # Only check cohorts with sufficient volume
            if weekly['volume'].mean() < MIN_SAMPLE_SIZE:
                continue

            history = weekly.iloc[:-1]
            current = weekly.iloc[-1]

            hist_mean = history['success_rate'].mean()
            hist_std = history['success_rate'].std()

            if hist_std == 0:
                continue

            z_score = (current['success_rate'] - hist_mean) / hist_std

            if abs(z_score) > threshold_std:
                anomalies.append({
                    'metric': 'success_rate',
                    'dimension': dimension,
                    'cohort': cohort_value,
                    'current_value': round(current['success_rate'], 4),
                    'historical_mean': round(hist_mean, 4),
                    'z_score': round(z_score, 2),
                    'direction': 'increase' if z_score > 0 else 'decrease',
                    'severity': 'high' if abs(z_score) > 3 else 'medium',
                    'week': current['week_start'].strftime('%Y-%m-%d'),
                    'volume': int(current['volume'])
                })

        return anomalies


def load_decisions(filepath: str) -> pd.DataFrame:
    """Load decisions from CSV."""
    return pd.read_csv(filepath, parse_dates=['timestamp'])


if __name__ == "__main__":
    # Demo usage
    import os

    data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'decisions.csv')

    if os.path.exists(data_path):
        decisions = load_decisions(data_path)
        engine = AnalyticsEngine(decisions)

        print("\n=== SCOREBOARD (Last 30 days) ===")
        scoreboard = engine.compute_scoreboard(time_window=30)
        print(f"Total decisions: {scoreboard['overall']['total_decisions']}")
        print(f"Success rate: {scoreboard['overall']['success_rate']['value']:.1%}")

        print("\n=== BY DECISION TYPE ===")
        for dt in scoreboard['by_decision_type']:
            print(f"  {dt['decision_type']}: {dt['success_rate']:.1%} ({dt['decision_volume']} decisions)")

        print("\n=== ANOMALIES ===")
        anomalies = engine.detect_anomalies()
        for a in anomalies[:5]:
            print(f"  {a['metric']}: {a['direction']} (z={a['z_score']})")
    else:
        print(f"Data file not found at {data_path}")
        print("Run data_gen/generator.py first to generate synthetic data.")
