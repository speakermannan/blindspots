"""
Synthetic Data Generator for Blind Spot 2

Generates realistic multi-game datasets with correlated distributions.
Key insight: discounts may boost short-term purchases but hurt retention in some cohorts.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional
import random

# Constants
GAMES = [
    {"game_id": "game_001", "name": "Dragon Quest Mobile", "genre": "RPG", "platform": "mobile"},
    {"game_id": "game_002", "name": "Speed Racer Pro", "genre": "Racing", "platform": "mobile"},
    {"game_id": "game_003", "name": "Battle Royale X", "genre": "Shooter", "platform": "PC"},
    {"game_id": "game_004", "name": "Puzzle Master", "genre": "Casual", "platform": "mobile"},
    {"game_id": "game_005", "name": "Strategy Empire", "genre": "Strategy", "platform": "PC"},
    {"game_id": "game_006", "name": "Fantasy MMO", "genre": "RPG", "platform": "PC"},
    {"game_id": "game_007", "name": "Card Legends", "genre": "Card", "platform": "mobile"},
    {"game_id": "game_008", "name": "Sports Manager 24", "genre": "Sports", "platform": "console"},
]

REGIONS = ["NA", "EU", "APAC", "LATAM"]
LIFECYCLE_STAGES = ["new", "active", "at_risk", "dormant", "reactivated"]
DECISION_TYPES = ["discount", "winback", "premium_offer", "no_action"]
RULES = ["rule_high_value", "rule_churn_risk", "rule_new_user", "rule_dormant", "rule_baseline"]

# Genre-specific behavior profiles
GENRE_PROFILES = {
    "RPG": {"base_spend": 45, "retention_mult": 1.2, "discount_sensitivity": 0.7},
    "Racing": {"base_spend": 20, "retention_mult": 0.9, "discount_sensitivity": 1.1},
    "Shooter": {"base_spend": 35, "retention_mult": 1.0, "discount_sensitivity": 0.8},
    "Casual": {"base_spend": 10, "retention_mult": 0.7, "discount_sensitivity": 1.3},
    "Strategy": {"base_spend": 55, "retention_mult": 1.3, "discount_sensitivity": 0.6},
    "Card": {"base_spend": 30, "retention_mult": 1.1, "discount_sensitivity": 0.9},
    "Sports": {"base_spend": 25, "retention_mult": 0.85, "discount_sensitivity": 1.0},
}

# Lifecycle stage behavior modifiers
LIFECYCLE_MODIFIERS = {
    "new": {"purchase_mult": 0.6, "retention_base": 0.7, "decision_weights": [0.1, 0.0, 0.3, 0.6]},
    "active": {"purchase_mult": 1.0, "retention_base": 0.85, "decision_weights": [0.15, 0.0, 0.25, 0.6]},
    "at_risk": {"purchase_mult": 0.4, "retention_base": 0.4, "decision_weights": [0.35, 0.25, 0.1, 0.3]},
    "dormant": {"purchase_mult": 0.15, "retention_base": 0.15, "decision_weights": [0.2, 0.5, 0.05, 0.25]},
    "reactivated": {"purchase_mult": 0.7, "retention_base": 0.6, "decision_weights": [0.25, 0.1, 0.2, 0.45]},
}


def generate_players(n_players: int, seed: Optional[int] = None) -> pd.DataFrame:
    """Generate player profiles with realistic feature distributions."""
    if seed is not None:
        np.random.seed(seed)
        random.seed(seed)

    players = []

    for i in range(n_players):
        game = random.choice(GAMES)
        genre_profile = GENRE_PROFILES[game["genre"]]
        lifecycle = np.random.choice(
            LIFECYCLE_STAGES,
            p=[0.15, 0.40, 0.20, 0.15, 0.10]  # Realistic distribution
        )
        lifecycle_mod = LIFECYCLE_MODIFIERS[lifecycle]

        # Generate correlated features
        base_engagement = np.random.beta(2, 5)  # Skewed toward lower engagement

        # Recency: days since last activity (correlated with lifecycle)
        if lifecycle == "dormant":
            recency = np.random.exponential(45) + 30
        elif lifecycle == "at_risk":
            recency = np.random.exponential(10) + 7
        elif lifecycle == "new":
            recency = np.random.exponential(2) + 0
        else:
            recency = np.random.exponential(3) + 0
        recency = min(recency, 180)

        # Sessions: correlated with engagement and lifecycle
        if lifecycle in ["active", "reactivated"]:
            sessions_30d = int(np.random.poisson(15 * (1 + base_engagement)))
        elif lifecycle == "new":
            sessions_30d = int(np.random.poisson(8 * (1 + base_engagement)))
        else:
            sessions_30d = int(np.random.poisson(3 * base_engagement + 1))

        # Spend: genre-based with engagement correlation
        if np.random.random() < 0.3:  # 30% are spenders
            spend_30d = max(0, np.random.lognormal(
                np.log(genre_profile["base_spend"]),
                1.2
            ) * (0.5 + base_engagement) * lifecycle_mod["purchase_mult"])
        else:
            spend_30d = 0

        # Social feature: friends who purchased
        friends_purchased_7d = np.random.poisson(1.5 * base_engagement)

        # Event participation
        event_active = np.random.random() < (0.3 + 0.4 * base_engagement)

        # Weekend player tendency
        is_weekend_heavy = np.random.random() < 0.35

        players.append({
            "player_id": f"player_{i:06d}",
            "game_id": game["game_id"],
            "game_name": game["name"],
            "genre": game["genre"],
            "platform": game["platform"],
            "region": np.random.choice(REGIONS, p=[0.35, 0.30, 0.25, 0.10]),
            "lifecycle_stage": lifecycle,
            "recency_days": round(recency, 1),
            "sessions_30d": sessions_30d,
            "spend_30d": round(spend_30d, 2),
            "event_active": event_active,
            "is_weekend_heavy": is_weekend_heavy,
            "friends_purchased_7d": friends_purchased_7d,
            "base_engagement": round(base_engagement, 3),
        })

    return pd.DataFrame(players)


def generate_decisions(players_df: pd.DataFrame,
                       start_date: datetime,
                       n_days: int = 90,
                       seed: Optional[int] = None) -> pd.DataFrame:
    """Generate decision logs with realistic patterns."""
    if seed is not None:
        np.random.seed(seed)
        random.seed(seed)

    decisions = []

    for _, player in players_df.iterrows():
        lifecycle_mod = LIFECYCLE_MODIFIERS[player["lifecycle_stage"]]
        genre_profile = GENRE_PROFILES[player["genre"]]

        # Each player gets 1-5 decisions over the period
        n_decisions = np.random.poisson(2) + 1
        n_decisions = min(n_decisions, 5)

        for _ in range(n_decisions):
            # Pick decision type based on lifecycle
            decision_type = np.random.choice(
                DECISION_TYPES,
                p=lifecycle_mod["decision_weights"]
            )

            # Match to rule
            if decision_type == "discount":
                rule = np.random.choice(["rule_churn_risk", "rule_high_value"], p=[0.6, 0.4])
            elif decision_type == "winback":
                rule = "rule_dormant"
            elif decision_type == "premium_offer":
                rule = np.random.choice(["rule_high_value", "rule_new_user"], p=[0.7, 0.3])
            else:
                rule = "rule_baseline"

            # Generate timestamp
            day_offset = np.random.randint(0, n_days)
            hour = np.random.choice(range(24), p=_get_hour_distribution())
            timestamp = start_date + timedelta(days=int(day_offset), hours=int(hour))


            # Calculate success probability based on features
            success_prob = _calculate_success_probability(
                player, decision_type, genre_profile, lifecycle_mod
            )

            # Determine actual success (with noise)
            success = np.random.random() < success_prob

            # Retention impact (key insight: discounts can hurt retention)
            retention_7d, retention_30d = _calculate_retention(
                player, decision_type, success, genre_profile, lifecycle_mod
            )

            decisions.append({
                "decision_id": f"dec_{len(decisions):08d}",
                "player_id": player["player_id"],
                "game_id": player["game_id"],
                "genre": player["genre"],
                "platform": player["platform"],
                "region": player["region"],
                "lifecycle_stage": player["lifecycle_stage"],
                "decision_type": decision_type,
                "matched_rule": rule,
                "timestamp": timestamp,
                "week": timestamp.isocalendar()[1],
                "success_probability": round(success_prob, 3),
                "success": success,
                "active_7d": retention_7d,
                "active_30d": retention_30d,
                # Player context at decision time
                "recency_days": player["recency_days"],
                "sessions_30d": player["sessions_30d"],
                "spend_30d": player["spend_30d"],
                "event_active": player["event_active"],
                "friends_purchased_7d": player["friends_purchased_7d"],
            })

    return pd.DataFrame(decisions)


def _get_hour_distribution() -> list:
    """Return realistic hour-of-day distribution for gaming."""
    # Peak hours: evening (18-23), secondary peak: afternoon
    probs = [0.01, 0.005, 0.005, 0.005, 0.005, 0.01,  # 0-5
             0.02, 0.03, 0.04, 0.05, 0.05, 0.05,       # 6-11
             0.06, 0.06, 0.05, 0.05, 0.06, 0.07,       # 12-17
             0.08, 0.09, 0.10, 0.09, 0.07, 0.04]       # 18-23
    return [p / sum(probs) for p in probs]


def _calculate_success_probability(player: pd.Series,
                                   decision_type: str,
                                   genre_profile: dict,
                                   lifecycle_mod: dict) -> float:
    """Calculate probability of decision success based on context."""
    base_prob = 0.15

    # Decision type effects
    if decision_type == "discount":
        base_prob = 0.35 * genre_profile["discount_sensitivity"]
    elif decision_type == "winback":
        base_prob = 0.12
    elif decision_type == "premium_offer":
        base_prob = 0.08
    else:  # no_action baseline
        base_prob = 0.05

    # Lifecycle adjustment
    base_prob *= lifecycle_mod["purchase_mult"]

    # Engagement boost
    base_prob *= (0.7 + 0.6 * player["base_engagement"])

    # Recency penalty
    if player["recency_days"] > 14:
        base_prob *= 0.7
    if player["recency_days"] > 30:
        base_prob *= 0.5

    # Social boost
    if player["friends_purchased_7d"] > 0:
        base_prob *= (1 + 0.1 * min(player["friends_purchased_7d"], 5))

    # Event participation boost
    if player["event_active"]:
        base_prob *= 1.15

    return min(max(base_prob, 0.01), 0.95)


def _calculate_retention(player: pd.Series,
                        decision_type: str,
                        success: bool,
                        genre_profile: dict,
                        lifecycle_mod: dict) -> tuple:
    """
    Calculate retention proxy.

    Key insight: Discounts boost short-term success but can hurt long-term retention
    in certain cohorts (creates discount dependency).
    """
    base_retention_7d = lifecycle_mod["retention_base"]
    base_retention_30d = lifecycle_mod["retention_base"] * 0.85

    # Genre modifier
    base_retention_7d *= genre_profile["retention_mult"]
    base_retention_30d *= genre_profile["retention_mult"]

    # Success boost
    if success:
        base_retention_7d *= 1.3
        base_retention_30d *= 1.2

    # Decision type effects on retention
    if decision_type == "discount":
        # Discounts boost short-term but can hurt long-term
        base_retention_7d *= 1.15
        # Discount dependency effect: hurts 30d retention for some cohorts
        if player["lifecycle_stage"] in ["active", "new"]:
            base_retention_30d *= 0.85  # Creates discount expectation
        else:
            base_retention_30d *= 1.05  # Helps at-risk/dormant
    elif decision_type == "premium_offer":
        # Premium offers slightly hurt if rejected
        if not success:
            base_retention_7d *= 0.95
            base_retention_30d *= 0.92
    elif decision_type == "winback":
        if success:
            base_retention_7d *= 1.4
            base_retention_30d *= 1.3

    # Add noise
    retention_7d = np.random.random() < min(max(base_retention_7d, 0.05), 0.98)
    retention_30d = np.random.random() < min(max(base_retention_30d, 0.03), 0.95)

    # 30d retention can't be true if 7d is false (simplification)
    if not retention_7d:
        retention_30d = np.random.random() < 0.1  # Small chance of return

    return retention_7d, retention_30d


def generate_dataset(n_players: int = 10000,
                     n_days: int = 90,
                     seed: int = 42) -> tuple:
    """Generate complete synthetic dataset."""
    start_date = datetime(2024, 10, 1)

    print(f"Generating {n_players} players...")
    players_df = generate_players(n_players, seed=seed)

    print(f"Generating decisions over {n_days} days...")
    decisions_df = generate_decisions(players_df, start_date, n_days, seed=seed)

    print(f"Generated {len(decisions_df)} decisions")
    print(f"Success rate: {decisions_df['success'].mean():.1%}")
    print(f"7-day retention: {decisions_df['active_7d'].mean():.1%}")
    print(f"30-day retention: {decisions_df['active_30d'].mean():.1%}")

    return players_df, decisions_df


def save_dataset(players_df: pd.DataFrame,
                 decisions_df: pd.DataFrame,
                 output_dir: str = "data") -> None:
    """Save datasets to CSV."""
    import os
    os.makedirs(output_dir, exist_ok=True)

    players_path = os.path.join(output_dir, "players.csv")
    decisions_path = os.path.join(output_dir, "decisions.csv")

    players_df.to_csv(players_path, index=False)
    decisions_df.to_csv(decisions_path, index=False)

    print(f"Saved players to {players_path}")
    print(f"Saved decisions to {decisions_path}")


if __name__ == "__main__":
    players, decisions = generate_dataset(n_players=10000, n_days=90, seed=42)
    save_dataset(players, decisions)
