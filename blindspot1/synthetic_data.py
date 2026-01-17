"""
synthetic_data.py - Synthetic Player Data Generator for NEXUS v2

Generates realistic player data with correlated features for testing
the decision engine. Includes new columns for time/calendar, location,
social signals, and in-game events.

PRIVACY NOTES:
- Location is at safe granularity (country/province only, NO ZIP/postal)
- No age or birthday fields
- Location does NOT affect discount eligibility (only timing suggestions)
"""

import pandas as pd
import numpy as np
from datetime import datetime
import random


# ============================================================
# CONFIGURATION
# ============================================================

COUNTRIES = ["US", "CA", "UK", "DE", "FR", "AU", "JP", "BR", "MX", "IN"]

PROVINCES_BY_COUNTRY = {
    "US": ["CA", "TX", "NY", "FL", "WA", "IL", "PA", "OH", "GA", "NC"],
    "CA": ["ON", "BC", "QC", "AB", "MB", "SK", "NS", "NB", "NL", "PE"],
    "UK": ["ENG", "SCT", "WLS", "NIR"],
    "DE": ["BY", "NW", "BW", "NI", "HE", "SN", "RP", "BE", "SH", "BB"],
    "FR": ["IDF", "ARA", "NAQ", "OCC", "HDF", "GES", "PAC", "PDL", "BFC", "NOR"],
    "AU": ["NSW", "VIC", "QLD", "WA", "SA", "TAS", "ACT", "NT"],
    "JP": ["TK", "OS", "KN", "AI", "FK", "HK", "KY", "SZ", "HG", "KC"],
    "BR": ["SP", "RJ", "MG", "BA", "RS", "PR", "PE", "CE", "PA", "SC"],
    "MX": ["CMX", "JAL", "NLE", "VER", "PUE", "GUA", "CHH", "MIC", "OAX", "TAM"],
    "IN": ["MH", "DL", "KA", "TN", "UP", "GJ", "WB", "RJ", "AP", "TG"]
}


def generate_synthetic_data(
    n_players: int = 100,
    event_active_probability: float = 0.3,
    holiday_probability: float = 0.15,
    seed: int = None
) -> pd.DataFrame:
    """
    Generate synthetic player data with realistic correlations.

    Args:
        n_players: Number of players to generate
        event_active_probability: Probability of in-game event being active
        holiday_probability: Probability of it being a holiday
        seed: Random seed for reproducibility

    Returns:
        DataFrame with all required columns
    """
    if seed is not None:
        np.random.seed(seed)
        random.seed(seed)

    data = []

    for i in range(n_players):
        player_id = f"player_{i+1:03d}"

        # Base player characteristics
        # Player archetype influences behavior
        archetype = np.random.choice(
            ["whale", "engaged", "casual", "lapsed", "new"],
            p=[0.05, 0.25, 0.35, 0.20, 0.15]
        )

        # Total spend based on archetype
        if archetype == "whale":
            total_spend = np.random.uniform(500, 2000)
        elif archetype == "engaged":
            total_spend = np.random.uniform(50, 300)
        elif archetype == "casual":
            total_spend = np.random.uniform(10, 80)
        elif archetype == "lapsed":
            total_spend = np.random.uniform(20, 150)
        else:  # new
            total_spend = np.random.uniform(0, 20)

        # Last purchase days ago based on archetype
        if archetype == "whale":
            last_purchase_days_ago = np.random.randint(0, 14)
        elif archetype == "engaged":
            last_purchase_days_ago = np.random.randint(0, 21)
        elif archetype == "casual":
            last_purchase_days_ago = np.random.randint(7, 45)
        elif archetype == "lapsed":
            last_purchase_days_ago = np.random.randint(30, 90)
        else:  # new
            last_purchase_days_ago = np.random.randint(0, 7)

        # Day of week (0=Mon, 6=Sun)
        day_of_week = np.random.randint(0, 7)
        is_weekend = day_of_week >= 5

        # Sessions influenced by weekend and archetype
        base_sessions = {
            "whale": 6, "engaged": 5, "casual": 2, "lapsed": 1, "new": 4
        }[archetype]

        # Weekend boost
        if is_weekend:
            sessions_last_7_days = base_sessions + np.random.randint(1, 4)
        else:
            sessions_last_7_days = base_sessions + np.random.randint(-1, 2)

        sessions_last_7_days = max(0, min(15, sessions_last_7_days))

        # Event active - correlates with higher sessions
        event_active = np.random.random() < event_active_probability
        if event_active:
            # Event boosts sessions
            sessions_last_7_days = min(15, sessions_last_7_days + np.random.randint(1, 3))
            # Event sometimes boosts spend for engaged players
            if archetype in ["whale", "engaged"] and np.random.random() < 0.4:
                total_spend *= 1.1

        # Holiday flag
        is_holiday = np.random.random() < holiday_probability

        # Local hour (simulated player's local time)
        # Slight bias toward evening hours for active players
        if sessions_last_7_days >= 4:
            # Probabilities sum to 1.0
            hour_probs = [0.02, 0.01, 0.01, 0.01, 0.01, 0.02, 0.03, 0.04, 0.04, 0.04,
                         0.04, 0.04, 0.05, 0.05, 0.05, 0.06, 0.07, 0.07, 0.08, 0.08,
                         0.07, 0.05, 0.04, 0.02]
            local_hour = int(np.random.choice(range(24), p=hour_probs))
        else:
            local_hour = np.random.randint(0, 24)

        # Location (safe granularity only)
        country = np.random.choice(COUNTRIES)
        province_or_state = np.random.choice(PROVINCES_BY_COUNTRY[country])

        # Friends purchased - social signal
        # Higher for engaged players, correlates slightly with purchase likelihood
        if archetype == "whale":
            friends_purchased_last_7_days = np.random.choice([2, 3, 4, 5], p=[0.2, 0.3, 0.3, 0.2])
        elif archetype == "engaged":
            friends_purchased_last_7_days = np.random.choice([1, 2, 3, 4], p=[0.3, 0.3, 0.25, 0.15])
        elif archetype == "casual":
            friends_purchased_last_7_days = np.random.choice([0, 1, 2], p=[0.5, 0.35, 0.15])
        else:
            friends_purchased_last_7_days = np.random.choice([0, 1, 2, 3], p=[0.4, 0.35, 0.15, 0.1])

        data.append({
            "player_id": player_id,
            "last_purchase_days_ago": int(last_purchase_days_ago),
            "total_spend": round(total_spend, 2),
            "sessions_last_7_days": int(sessions_last_7_days),
            "country": country,
            "province_or_state": province_or_state,
            "local_hour": int(local_hour),
            "day_of_week": int(day_of_week),
            "is_weekend": bool(is_weekend),
            "is_holiday": bool(is_holiday),
            "event_active": bool(event_active),
            "friends_purchased_last_7_days": int(friends_purchased_last_7_days)
        })

    return pd.DataFrame(data)


def save_sample_csv(n_players: int = 50, filepath: str = "./sample.csv", seed: int = 42):
    """
    Generate and save a sample CSV file.

    Args:
        n_players: Number of players
        filepath: Output file path
        seed: Random seed for reproducibility
    """
    df = generate_synthetic_data(n_players=n_players, seed=seed)
    df.to_csv(filepath, index=False)
    print(f"Generated {filepath} with {n_players} players")
    return df


if __name__ == "__main__":
    # Generate sample data when run directly
    df = save_sample_csv(n_players=50, seed=42)
    print("\nSample data preview:")
    print(df.head(10).to_string())
    print(f"\nColumns: {list(df.columns)}")
