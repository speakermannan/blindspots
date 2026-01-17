"""
agent_logic.py - The "brain" of Mini Agent

This module contains all the decision-making logic for player recommendations.
It analyzes player data and returns recommendations with confidence scores.

Decision Rules (v0):
1. If last_purchase_days_ago >= 14 AND sessions_last_7_days >= 3 => "Offer 10% discount"
2. If total_spend in top 5% of all players => "Premium bundle, no discount"
3. Otherwise => "No action"
"""

import pandas as pd
from datetime import datetime
import json
import os


def calculate_spend_percentile(player_spend: float, all_spends: pd.Series) -> float:
    """
    Calculate what percentile a player's spend falls into.

    Args:
        player_spend: The individual player's total spend
        all_spends: Series of all players' total spends

    Returns:
        Percentile as a float (0-100)
    """
    # Count how many players have spent less than this player
    players_below = (all_spends < player_spend).sum()
    total_players = len(all_spends)

    # Calculate percentile (what % of players are below this one)
    percentile = (players_below / total_players) * 100
    return percentile


def determine_confidence(row: pd.Series, recommendation: str) -> str:
    """
    Determine confidence level based on how strongly the rule matches.

    Confidence levels:
    - High: Strong rule match (e.g., last_purchase >= 21 days AND sessions >= 5)
    - Medium: Barely matches the threshold
    - Low: No clear rule match (for "No action" cases)

    Args:
        row: A single player's data row
        recommendation: The recommendation that was made

    Returns:
        Confidence level as string: "High", "Medium", or "Low"
    """
    last_purchase = row['last_purchase_days_ago']
    sessions = row['sessions_last_7_days']

    if recommendation == "Offer 10% discount":
        # High confidence: significantly exceeds thresholds
        if last_purchase >= 21 and sessions >= 5:
            return "High"
        # Medium confidence: just meets thresholds
        elif last_purchase >= 14 and sessions >= 3:
            return "Medium"
        else:
            return "Low"

    elif recommendation == "Premium bundle, no discount":
        # Premium players always get high confidence (they're top spenders)
        return "High"

    else:  # "No action"
        # Low confidence because we don't have a clear signal
        return "Low"


def generate_explanation(row: pd.Series, recommendation: str, confidence: str, percentile: float = None) -> str:
    """
    Generate a human-readable explanation for the recommendation.

    Args:
        row: A single player's data row
        recommendation: The recommendation made
        confidence: The confidence level
        percentile: The player's spend percentile (if calculated)

    Returns:
        Explanation string
    """
    last_purchase = row['last_purchase_days_ago']
    sessions = row['sessions_last_7_days']
    total_spend = row['total_spend']

    if recommendation == "Offer 10% discount":
        return (f"Player hasn't purchased in {last_purchase} days but remains engaged "
                f"with {sessions} sessions in the last week. A discount may re-activate spending.")

    elif recommendation == "Premium bundle, no discount":
        return (f"Player is a top spender (${total_spend:.2f}, top {100-percentile:.1f}%). "
                f"Premium offers maintain value perception.")

    else:  # "No action"
        return (f"Player shows {sessions} recent sessions and purchased {last_purchase} days ago. "
                f"No intervention needed at this time.")


def analyze_player(row: pd.Series, all_spends: pd.Series) -> dict:
    """
    Analyze a single player and generate a recommendation.

    This is the main decision function that applies all rules.

    Args:
        row: A single player's data row
        all_spends: Series of all players' total spends (for percentile calculation)

    Returns:
        Dictionary with: recommendation, confidence, explanation
    """
    # Extract player data
    last_purchase = row['last_purchase_days_ago']
    sessions = row['sessions_last_7_days']
    total_spend = row['total_spend']

    # Calculate this player's spend percentile
    percentile = calculate_spend_percentile(total_spend, all_spends)

    # Apply decision rules in priority order
    # Rule 2 first: Check if player is a top 5% spender (percentile >= 95)
    if percentile >= 95:
        recommendation = "Premium bundle, no discount"
    # Rule 1: Check if player is lapsed but engaged
    elif last_purchase >= 14 and sessions >= 3:
        recommendation = "Offer 10% discount"
    # Default: No action needed
    else:
        recommendation = "No action"

    # Determine confidence level
    confidence = determine_confidence(row, recommendation)

    # Generate explanation
    explanation = generate_explanation(row, recommendation, confidence, percentile)

    return {
        'recommendation': recommendation,
        'confidence': confidence,
        'explanation': explanation,
        'spend_percentile': percentile
    }


def analyze_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Analyze all players in a DataFrame.

    Args:
        df: DataFrame with player data

    Returns:
        DataFrame with added columns: recommendation, confidence, explanation
    """
    # Get all spends for percentile calculations
    all_spends = df['total_spend']

    # Analyze each player
    results = df.apply(lambda row: analyze_player(row, all_spends), axis=1)

    # Extract results into separate columns
    df = df.copy()  # Don't modify original
    df['recommendation'] = results.apply(lambda x: x['recommendation'])
    df['confidence'] = results.apply(lambda x: x['confidence'])
    df['explanation'] = results.apply(lambda x: x['explanation'])
    df['spend_percentile'] = results.apply(lambda x: x['spend_percentile'])

    return df


def get_recommendation_summary(df: pd.DataFrame) -> dict:
    """
    Generate a summary of all recommendations.

    Args:
        df: DataFrame with recommendation column

    Returns:
        Dictionary with counts for each recommendation type
    """
    summary = df['recommendation'].value_counts().to_dict()

    # Ensure all recommendation types are present
    for rec in ["Offer 10% discount", "Premium bundle, no discount", "No action"]:
        if rec not in summary:
            summary[rec] = 0

    return summary


def write_audit_log(filename: str, df: pd.DataFrame, log_path: str = "./audit_log.jsonl"):
    """
    Write an audit log entry for this analysis run.

    The audit log is a JSON Lines file where each line is a separate JSON object.
    This format is easy to append to and parse.

    Args:
        filename: Name of the uploaded file
        df: DataFrame with recommendations
        log_path: Path to the audit log file
    """
    # Get recommendation summary
    summary = get_recommendation_summary(df)

    # Calculate overall confidence distribution
    confidence_dist = df['confidence'].value_counts().to_dict()

    # Create audit entry
    audit_entry = {
        'timestamp': datetime.now().isoformat(),
        'filename': filename,
        'total_rows': len(df),
        'recommendation_summary': summary,
        'confidence_distribution': confidence_dist,
        'explanation': (
            f"Analyzed {len(df)} players. "
            f"{summary.get('Offer 10% discount', 0)} recommended for discount, "
            f"{summary.get('Premium bundle, no discount', 0)} for premium bundle, "
            f"{summary.get('No action', 0)} no action needed."
        )
    }

    # Append to log file (create if doesn't exist)
    with open(log_path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(audit_entry) + '\n')

    return audit_entry
