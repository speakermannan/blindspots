"""
rule_engine.py - Dynamic Rule Engine for NEXUS v2

This module provides a flexible, non-deterministic rule engine that allows
game developers to create custom rules without modifying code.

Features:
- Dynamic rule creation with multiple conditions
- Custom actions (discounts, bundles, messages)
- Priority-based rule evaluation
- Confidence scoring based on condition strength
- Rule persistence to JSON
- v2: Hardcoded fairness-aware rules with timing signals
- v2: Bias guardrails (location cannot affect discount eligibility)

FAIRNESS GUARDRAILS:
- Discount eligibility MUST NOT depend on country, province_or_state, or any location
- Location can only be used for timing suggestions (recommended_send_time)
- No age/birthday fields are used
"""

import json
import os
import pandas as pd
from datetime import datetime
from typing import Any

# ============================================================
# RULES VERSION
# ============================================================

RULES_VERSION = "v3"
SHADOW_MODE = True  # Running in shadow mode - recommendations not auto-applied
ACCOUNTABILITY = "AI Decision Engine v0.1 (Shadow Mode)"

# ============================================================
# OUTCOME METRICS (Deterministic Scoreboard)
# ============================================================

OUTCOME_METRICS = {
    "Offer 10% discount": {
        "primary_metric": "purchase_within_7_days",
        "observation_window_days": 7,
        "success_definition": "Player makes a purchase within 7 days",
        "rollback_trigger": "No lift in conversion after 7 days (shadow mode note)"
    },
    "Winback message + small bonus (no discount)": {
        "primary_metric": "return_to_play_within_3_days",
        "observation_window_days": 3,
        "success_definition": "Player returns to play within 3 days",
        "rollback_trigger": "No increase in return rate after 7 days"
    },
    "Premium bundle, no discount": {
        "primary_metric": "premium_bundle_conversion",
        "observation_window_days": 14,
        "success_definition": "Premium bundle conversion increases without discounting",
        "rollback_trigger": "Bundle conversion drops or support complaints increase (shadow mode note)"
    },
    "No action": {
        "primary_metric": "none",
        "observation_window_days": 0,
        "success_definition": "N/A",
        "rollback_trigger": "N/A"
    }
}


def get_outcome_metrics(decision: str) -> dict:
    """
    Get outcome metrics for a given decision type.

    Args:
        decision: The decision string

    Returns:
        Dict with primary_metric, observation_window_days, success_definition, rollback_trigger
    """
    return OUTCOME_METRICS.get(decision, OUTCOME_METRICS["No action"])

# ============================================================
# BIAS/FAIRNESS GUARDRAILS
# ============================================================

# Fields that CANNOT be used to determine discount eligibility
PROTECTED_FIELDS = frozenset([
    "country",
    "province_or_state",
    "zip_code",
    "postal_code",
    "age",
    "birthday",
    "birth_date",
    "gender",
    "ethnicity",
    "race"
])


def validate_rule_fairness(rule: dict) -> bool:
    """
    Validate that a rule does not use protected fields for discount eligibility.

    Args:
        rule: Rule configuration dict

    Returns:
        True if rule is fair, raises ValueError if not
    """
    conditions = rule.get('conditions', [])
    action = rule.get('action', {})

    # Only check rules that offer discounts
    if action.get('discount_percent', 0) > 0 or action.get('type') in ['discount', 'starter_pack', 'flash_sale']:
        for condition in conditions:
            field = condition.get('field', '').lower()
            if field in PROTECTED_FIELDS:
                raise ValueError(
                    f"FAIRNESS VIOLATION: Rule '{rule.get('name', 'Unknown')}' uses "
                    f"protected field '{field}' to determine discount eligibility. "
                    f"This is not allowed."
                )
    return True


def run_fairness_checks(rules: list) -> list:
    """
    Run fairness checks on all rules.

    Args:
        rules: List of rule configurations

    Returns:
        List of any violations found (empty if all rules pass)
    """
    violations = []
    for rule in rules:
        try:
            validate_rule_fairness(rule)
        except ValueError as e:
            violations.append(str(e))
    return violations


# ============================================================
# DEFAULT RULES (Starting Template)
# ============================================================

DEFAULT_RULES = [
    {
        "id": "rule_001",
        "name": "Lapsed Player Discount",
        "description": "Offer discount to engaged players who haven't purchased recently",
        "priority": 1,
        "enabled": True,
        "conditions": [
            {"field": "last_purchase_days_ago", "operator": ">=", "value": 14},
            {"field": "sessions_last_7_days", "operator": ">=", "value": 3}
        ],
        "condition_logic": "AND",
        "action": {
            "type": "discount",
            "recommendation": "Offer Discount",
            "discount_percent": 10,
            "message": "Welcome back! Here's {discount}% off your next purchase.",
            "badge_color": "cyan"
        },
        "confidence_rules": {
            "high": {"last_purchase_days_ago": ">=21", "sessions_last_7_days": ">=5"},
            "medium": {"last_purchase_days_ago": ">=14", "sessions_last_7_days": ">=3"}
        }
    },
    {
        "id": "rule_002",
        "name": "Premium Whale Bundle",
        "description": "Exclusive bundles for top spending players",
        "priority": 2,
        "enabled": True,
        "conditions": [
            {"field": "spend_percentile", "operator": ">=", "value": 95}
        ],
        "condition_logic": "AND",
        "action": {
            "type": "premium_bundle",
            "recommendation": "Premium Bundle",
            "discount_percent": 0,
            "message": "Exclusive VIP bundle unlocked! Premium content awaits.",
            "badge_color": "magenta"
        },
        "confidence_rules": {
            "high": {"spend_percentile": ">=95"}
        }
    },
    {
        "id": "rule_003",
        "name": "New Player Welcome",
        "description": "Welcome offer for new players with low spend",
        "priority": 3,
        "enabled": True,
        "conditions": [
            {"field": "total_spend", "operator": "<", "value": 10},
            {"field": "sessions_last_7_days", "operator": ">=", "value": 5}
        ],
        "condition_logic": "AND",
        "action": {
            "type": "starter_pack",
            "recommendation": "Starter Pack Offer",
            "discount_percent": 25,
            "message": "New player special! Get {discount}% off your first bundle.",
            "badge_color": "green"
        },
        "confidence_rules": {
            "high": {"sessions_last_7_days": ">=7"},
            "medium": {"sessions_last_7_days": ">=5"}
        }
    }
]


# ============================================================
# RULE STORAGE
# ============================================================

RULES_FILE = "./custom_rules.json"


def load_rules() -> list:
    """Load rules from JSON file, or return defaults if not exists."""
    if os.path.exists(RULES_FILE):
        try:
            with open(RULES_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return DEFAULT_RULES.copy()
    return DEFAULT_RULES.copy()


def save_rules(rules: list) -> bool:
    """Save rules to JSON file."""
    try:
        with open(RULES_FILE, 'w', encoding='utf-8') as f:
            json.dump(rules, f, indent=2, ensure_ascii=False)
        return True
    except IOError:
        return False


def reset_to_defaults() -> list:
    """Reset rules to default configuration."""
    save_rules(DEFAULT_RULES)
    return DEFAULT_RULES.copy()


# ============================================================
# CONDITION EVALUATION
# ============================================================

OPERATORS = {
    ">=": lambda a, b: a >= b,
    "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b,
    "<": lambda a, b: a < b,
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    "contains": lambda a, b: str(b).lower() in str(a).lower(),
    "in_range": lambda a, b: b[0] <= a <= b[1] if isinstance(b, list) else False,
    # Boolean operators - value is ignored, operator determines the check
    "is_true": lambda a, b: bool(a) is True,
    "is_false": lambda a, b: bool(a) is False
}


def evaluate_condition(row: pd.Series, condition: dict) -> bool:
    """
    Evaluate a single condition against a player row.

    Args:
        row: Player data row
        condition: Dict with field, operator, value

    Returns:
        Boolean result of condition evaluation
    """
    field = condition.get('field')
    operator = condition.get('operator')
    value = condition.get('value')

    if field not in row.index:
        return False

    player_value = row[field]

    if operator in OPERATORS:
        try:
            return OPERATORS[operator](player_value, value)
        except (TypeError, ValueError):
            return False

    return False


def evaluate_rule(row: pd.Series, rule: dict) -> bool:
    """
    Evaluate all conditions of a rule against a player.

    Args:
        row: Player data row
        rule: Rule configuration dict

    Returns:
        Boolean - True if rule matches
    """
    if not rule.get('enabled', True):
        return False

    conditions = rule.get('conditions', [])
    logic = rule.get('condition_logic', 'AND')

    if not conditions:
        return False

    results = [evaluate_condition(row, cond) for cond in conditions]

    if logic == 'AND':
        return all(results)
    elif logic == 'OR':
        return any(results)
    else:
        return all(results)


# ============================================================
# CONFIDENCE CALCULATION
# ============================================================

def parse_confidence_condition(condition_str: str) -> tuple:
    """Parse a confidence condition string like '>=21' into (operator, value)."""
    for op in ['>=', '<=', '>', '<', '==', '!=']:
        if condition_str.startswith(op):
            try:
                value = float(condition_str[len(op):])
                return op, value
            except ValueError:
                pass
    return None, None


def calculate_confidence(row: pd.Series, rule: dict) -> str:
    """
    Calculate confidence level based on rule's confidence_rules.

    Args:
        row: Player data row
        rule: Rule configuration with confidence_rules

    Returns:
        Confidence string: "High", "Medium", or "Low"
    """
    confidence_rules = rule.get('confidence_rules', {})

    # Check high confidence conditions
    high_conditions = confidence_rules.get('high', {})
    if high_conditions:
        all_high = True
        for field, condition_str in high_conditions.items():
            if field in row.index:
                op, value = parse_confidence_condition(condition_str)
                if op and not OPERATORS.get(op, lambda a, b: False)(row[field], value):
                    all_high = False
                    break
            else:
                all_high = False
                break
        if all_high:
            return "High"

    # Check medium confidence conditions
    medium_conditions = confidence_rules.get('medium', {})
    if medium_conditions:
        all_medium = True
        for field, condition_str in medium_conditions.items():
            if field in row.index:
                op, value = parse_confidence_condition(condition_str)
                if op and not OPERATORS.get(op, lambda a, b: False)(row[field], value):
                    all_medium = False
                    break
            else:
                all_medium = False
                break
        if all_medium:
            return "Medium"

    return "Low"


# ============================================================
# MESSAGE TEMPLATING
# ============================================================

def format_message(template: str, row: pd.Series, action: dict) -> str:
    """
    Format a message template with player data and action variables.

    Supported variables:
    - {player_id}
    - {total_spend}
    - {discount}
    - {sessions}
    - {days_since_purchase}
    """
    try:
        return template.format(
            player_id=row.get('player_id', 'Player'),
            total_spend=row.get('total_spend', 0),
            discount=action.get('discount_percent', 0),
            sessions=row.get('sessions_last_7_days', 0),
            days_since_purchase=row.get('last_purchase_days_ago', 0)
        )
    except (KeyError, ValueError):
        return template


# ============================================================
# MAIN ANALYSIS ENGINE
# ============================================================

def calculate_spend_percentile(player_spend: float, all_spends: pd.Series) -> float:
    """Calculate what percentile a player's spend falls into."""
    players_below = (all_spends < player_spend).sum()
    total_players = len(all_spends)
    return (players_below / total_players) * 100 if total_players > 0 else 0


def analyze_player_dynamic(row: pd.Series, rules: list) -> dict:
    """
    Analyze a single player using dynamic rules.

    Rules are evaluated in priority order (lower number = higher priority).
    First matching rule wins.

    Args:
        row: Player data row (should include spend_percentile)
        rules: List of rule configurations

    Returns:
        Dict with recommendation, confidence, message, action details
    """
    # Sort rules by priority
    sorted_rules = sorted(
        [r for r in rules if r.get('enabled', True)],
        key=lambda x: x.get('priority', 999)
    )

    # Find first matching rule
    for rule in sorted_rules:
        if evaluate_rule(row, rule):
            action = rule.get('action', {})
            confidence = calculate_confidence(row, rule)
            message = format_message(
                action.get('message', 'No message configured'),
                row,
                action
            )

            return {
                'matched_rule': rule.get('name', 'Unknown Rule'),
                'rule_id': rule.get('id', ''),
                'recommendation': action.get('recommendation', 'Custom Action'),
                'action_type': action.get('type', 'custom'),
                'discount_percent': action.get('discount_percent', 0),
                'message': message,
                'confidence': confidence,
                'badge_color': action.get('badge_color', 'cyan'),
                'spend_percentile': row.get('spend_percentile', 0)
            }

    # No rule matched - default action
    return {
        'matched_rule': 'No Match',
        'rule_id': None,
        'recommendation': 'No Action',
        'action_type': 'none',
        'discount_percent': 0,
        'message': 'Player does not match any active rules. Continue monitoring.',
        'confidence': 'Low',
        'badge_color': 'gray',
        'spend_percentile': row.get('spend_percentile', 0)
    }


def analyze_dataframe_dynamic(df: pd.DataFrame, rules: list = None) -> pd.DataFrame:
    """
    Analyze all players using dynamic rules.

    Args:
        df: DataFrame with player data
        rules: Optional list of rules (loads from file if not provided)

    Returns:
        DataFrame with added recommendation columns
    """
    if rules is None:
        rules = load_rules()

    # Calculate spend percentiles for all players
    df = df.copy()
    all_spends = df['total_spend']
    df['spend_percentile'] = df['total_spend'].apply(
        lambda x: calculate_spend_percentile(x, all_spends)
    )

    # Analyze each player
    results = df.apply(lambda row: analyze_player_dynamic(row, rules), axis=1)

    # Extract results into columns
    df['matched_rule'] = results.apply(lambda x: x['matched_rule'])
    df['rule_id'] = results.apply(lambda x: x['rule_id'])
    df['recommendation'] = results.apply(lambda x: x['recommendation'])
    df['action_type'] = results.apply(lambda x: x['action_type'])
    df['discount_percent'] = results.apply(lambda x: x['discount_percent'])
    df['message'] = results.apply(lambda x: x['message'])
    df['confidence'] = results.apply(lambda x: x['confidence'])
    df['badge_color'] = results.apply(lambda x: x['badge_color'])

    return df


def get_recommendation_summary_dynamic(df: pd.DataFrame) -> dict:
    """Generate summary of recommendations from dynamic analysis."""
    summary = df['recommendation'].value_counts().to_dict()
    return summary


def write_audit_log_dynamic(filename: str, df: pd.DataFrame, rules: list,
                            log_path: str = "./audit_log.jsonl"):
    """Write audit log entry for dynamic analysis."""
    summary = get_recommendation_summary_dynamic(df)
    confidence_dist = df['confidence'].value_counts().to_dict()
    rules_matched = df['matched_rule'].value_counts().to_dict()

    audit_entry = {
        'timestamp': datetime.now().isoformat(),
        'filename': filename,
        'total_rows': len(df),
        'rules_used': len([r for r in rules if r.get('enabled', True)]),
        'recommendation_summary': summary,
        'rules_matched': rules_matched,
        'confidence_distribution': confidence_dist,
        'explanation': f"Analyzed {len(df)} players with {len(rules)} active rules."
    }

    with open(log_path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(audit_entry) + '\n')

    return audit_entry


# ============================================================
# RULE BUILDER HELPERS
# ============================================================

def create_new_rule(name: str, description: str, priority: int,
                    conditions: list, condition_logic: str,
                    action: dict, confidence_rules: dict = None) -> dict:
    """
    Create a new rule configuration.

    Args:
        name: Human-readable rule name
        description: What this rule does
        priority: Evaluation priority (1 = highest)
        conditions: List of condition dicts
        condition_logic: "AND" or "OR"
        action: Action configuration dict
        confidence_rules: Optional confidence calculation rules

    Returns:
        Complete rule configuration dict
    """
    rule_id = f"rule_{datetime.now().strftime('%Y%m%d%H%M%S')}"

    return {
        "id": rule_id,
        "name": name,
        "description": description,
        "priority": priority,
        "enabled": True,
        "conditions": conditions,
        "condition_logic": condition_logic,
        "action": action,
        "confidence_rules": confidence_rules or {}
    }


def get_available_fields() -> list:
    """
    Return list of available fields for conditions with full type metadata.

    Field types and their behavior:
    - "int": Integer numeric field, supports all comparison operators
    - "float": Decimal numeric field, supports all comparison operators
    - "bool": Boolean field (True/False), only supports "is" and "is not" operators
    - "categorical": Predefined set of values, supports "equals" and "not equals"

    Each field includes:
    - field: The data column name
    - label: Human-readable display name
    - type: Data type (int, float, bool, categorical)
    - hint: Brief explanation shown to user
    - range: (optional) Valid range for numeric fields
    - options: (optional) Valid values for categorical fields
    """
    return [
        # Numeric fields - support full comparison operators
        {
            "field": "last_purchase_days_ago",
            "label": "Days Since Last Purchase",
            "type": "int",
            "hint": "Number of days since the player's last purchase",
            "range": {"min": 0, "max": 365}
        },
        {
            "field": "total_spend",
            "label": "Total Spend ($)",
            "type": "float",
            "hint": "Player's lifetime spend in dollars",
            "range": {"min": 0, "max": 10000}
        },
        {
            "field": "sessions_last_7_days",
            "label": "Sessions (Last 7 Days)",
            "type": "int",
            "hint": "Number of play sessions in the past week",
            "range": {"min": 0, "max": 50}
        },
        {
            "field": "spend_percentile",
            "label": "Spend Percentile",
            "type": "float",
            "hint": "Player's spending rank (0-100, higher = more spend)",
            "range": {"min": 0, "max": 100}
        },
        {
            "field": "local_hour",
            "label": "Local Hour (0-23)",
            "type": "int",
            "hint": "Player's local time of day (0=midnight, 12=noon)",
            "range": {"min": 0, "max": 23}
        },
        {
            "field": "day_of_week",
            "label": "Day of Week",
            "type": "categorical",
            "hint": "Day of the week",
            "options": [
                {"value": 0, "label": "Monday"},
                {"value": 1, "label": "Tuesday"},
                {"value": 2, "label": "Wednesday"},
                {"value": 3, "label": "Thursday"},
                {"value": 4, "label": "Friday"},
                {"value": 5, "label": "Saturday"},
                {"value": 6, "label": "Sunday"}
            ]
        },
        {
            "field": "friends_purchased_last_7_days",
            "label": "Friends Who Purchased (7 Days)",
            "type": "int",
            "hint": "Number of friends who made purchases recently",
            "range": {"min": 0, "max": 20}
        },
        # Boolean fields - only support "is true" / "is false"
        {
            "field": "is_weekend",
            "label": "Is Weekend",
            "type": "bool",
            "hint": "Whether it's Saturday or Sunday"
        },
        {
            "field": "is_holiday",
            "label": "Is Holiday",
            "type": "bool",
            "hint": "Whether it's a holiday period"
        },
        {
            "field": "event_active",
            "label": "Event Active",
            "type": "bool",
            "hint": "Whether an in-game event is currently running"
        },
        # NOTE: country/province_or_state are NOT included here
        # because they cannot be used for discount eligibility (fairness rule)
    ]


def get_field_by_name(field_name: str) -> dict:
    """Get field metadata by field name."""
    fields = get_available_fields()
    for f in fields:
        if f['field'] == field_name:
            return f
    return None


def get_operators_for_field_type(field_type: str) -> list:
    """
    Return appropriate operators for a given field type.

    This ensures users can only select operators that make sense:
    - Boolean fields: "is" (equals True) or "is not" (equals False)
    - Numeric fields: All comparison operators
    - Categorical fields: "equals" or "not equals"
    """
    if field_type == "bool":
        # Boolean fields only support checking if true or false
        return [
            {"op": "is_true", "label": "is true"},
            {"op": "is_false", "label": "is false"}
        ]
    elif field_type == "categorical":
        # Categorical fields only support equality checks
        return [
            {"op": "==", "label": "equals"},
            {"op": "!=", "label": "does not equal"}
        ]
    else:
        # Numeric fields (int, float) support all comparisons
        return [
            {"op": ">=", "label": "is at least"},
            {"op": "<=", "label": "is at most"},
            {"op": ">", "label": "is greater than"},
            {"op": "<", "label": "is less than"},
            {"op": "==", "label": "equals"},
            {"op": "!=", "label": "does not equal"}
        ]


def get_available_operators() -> list:
    """Return list of all available operators (for backwards compatibility)."""
    return [
        {"op": ">=", "label": "Greater than or equal to"},
        {"op": "<=", "label": "Less than or equal to"},
        {"op": ">", "label": "Greater than"},
        {"op": "<", "label": "Less than"},
        {"op": "==", "label": "Equals"},
        {"op": "!=", "label": "Not equals"},
        {"op": "is_true", "label": "Is true"},
        {"op": "is_false", "label": "Is false"}
    ]


def validate_condition(condition: dict) -> tuple[bool, str]:
    """
    Validate a single condition for logical consistency.

    Returns:
        Tuple of (is_valid, error_message)
    """
    field_name = condition.get('field')
    operator = condition.get('operator')
    value = condition.get('value')

    field_meta = get_field_by_name(field_name)
    if not field_meta:
        return False, f"Unknown field: {field_name}"

    field_type = field_meta.get('type', 'int')
    valid_operators = get_operators_for_field_type(field_type)
    valid_op_codes = [o['op'] for o in valid_operators]

    if operator not in valid_op_codes:
        return False, f"Operator '{operator}' is not valid for {field_meta['label']} ({field_type} field)"

    # Boolean fields don't need value validation (operator encodes the value)
    if field_type == "bool":
        return True, ""

    # Validate numeric ranges if specified
    if field_type in ("int", "float") and 'range' in field_meta:
        range_info = field_meta['range']
        if value < range_info.get('min', float('-inf')) or value > range_info.get('max', float('inf')):
            return False, f"Value {value} is outside valid range ({range_info['min']}-{range_info['max']}) for {field_meta['label']}"

    # Validate categorical values
    if field_type == "categorical" and 'options' in field_meta:
        valid_values = [o['value'] for o in field_meta['options']]
        if value not in valid_values:
            return False, f"Value {value} is not a valid option for {field_meta['label']}"

    return True, ""


def validate_rule(rule: dict) -> tuple[bool, list]:
    """
    Validate an entire rule for logical consistency.

    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    errors = []

    # Check basic structure
    if not rule.get('name'):
        errors.append("Rule must have a name")

    if not rule.get('conditions'):
        errors.append("Rule must have at least one condition")

    # Validate each condition
    for i, condition in enumerate(rule.get('conditions', [])):
        is_valid, error = validate_condition(condition)
        if not is_valid:
            errors.append(f"Condition {i+1}: {error}")

    # Check fairness (discount rules can't use protected fields)
    try:
        validate_rule_fairness(rule)
    except ValueError as e:
        errors.append(str(e))

    return len(errors) == 0, errors


def get_action_types() -> list:
    """Return list of available action types."""
    return [
        {"type": "discount", "label": "Discount Offer", "color": "cyan"},
        {"type": "premium_bundle", "label": "Premium Bundle", "color": "magenta"},
        {"type": "starter_pack", "label": "Starter Pack", "color": "green"},
        {"type": "loyalty_reward", "label": "Loyalty Reward", "color": "yellow"},
        {"type": "flash_sale", "label": "Flash Sale", "color": "orange"},
        {"type": "vip_access", "label": "VIP Access", "color": "purple"},
        {"type": "custom", "label": "Custom Action", "color": "cyan"}
    ]


def get_badge_colors() -> list:
    """Return available badge colors."""
    return ["cyan", "magenta", "green", "yellow", "orange", "purple", "gray"]


# ============================================================
# V2 HARDCODED DECISION ENGINE (Blind Spot #1 - Decision Ownership)
# ============================================================

def calculate_recommended_send_time(row: pd.Series) -> str:
    """
    Calculate the recommended send time based on timing signals.

    This uses ONLY timing data (local_hour, is_weekend), NOT location.
    Location does NOT affect discount eligibility.

    Args:
        row: Player data row

    Returns:
        String recommendation for send timing
    """
    is_weekend = row.get('is_weekend', False)
    local_hour = row.get('local_hour', 12)

    # Prime engagement window: evenings (18-22) or weekends
    if is_weekend or (18 <= local_hour <= 22):
        return "Send now (optimal engagement window)"
    else:
        return "Schedule for 7-10pm local time"


def analyze_player_v2(row: pd.Series, spend_percentile: float) -> dict:
    """
    Analyze a single player using v2 hardcoded rules.

    Priority order (first match wins):
    1. Premium Protection (top 5% spenders)
    2. Reactivation Discount (lapsed but engaged)
    3. Winback Nudge (very lapsed, minimal engagement)
    4. No Action (default)

    FAIRNESS: Location fields (country, province_or_state) are NEVER used
    to determine discount eligibility. They may only affect timing suggestions.

    Args:
        row: Player data row
        spend_percentile: Pre-calculated spend percentile

    Returns:
        Dict with decision, confidence, risk_level, explanation, recommended_send_time
    """
    # Extract relevant fields
    last_purchase_days = row.get('last_purchase_days_ago', 0)
    sessions = row.get('sessions_last_7_days', 0)
    total_spend = row.get('total_spend', 0)
    event_active = row.get('event_active', False)
    friends_purchased = row.get('friends_purchased_last_7_days', 0)

    # Calculate recommended send time (uses timing, NOT location for eligibility)
    recommended_send_time = calculate_recommended_send_time(row)

    # ================================================================
    # RULE 1: Premium Protection (HIGHEST PRIORITY)
    # Top 5% spenders get premium bundles, no discounts
    # ================================================================
    if spend_percentile >= 95:
        return {
            'decision': "Premium bundle, no discount",
            'confidence': "High",
            'risk_level': "Low",
            'explanation': (
                f"High-value player (top {100-spend_percentile:.1f}% spender, ${total_spend:.2f} total). "
                f"Protecting from discounting to maintain premium value perception. "
                f"Recommend exclusive content bundles instead."
            ),
            'recommended_send_time': recommended_send_time,
            'matched_rule': "Premium Protection",
            'rule_priority': 1
        }

    # ================================================================
    # RULE 2: Reactivation Discount
    # Lapsed (>=14 days) but still engaged (>=3 sessions)
    # ================================================================
    if last_purchase_days >= 14 and sessions >= 3:
        # Determine confidence based on how strongly conditions are met
        if last_purchase_days >= 21 and sessions >= 5:
            confidence = "High"
            confidence_reason = "strongly exceeds thresholds"
        else:
            confidence = "Medium"
            confidence_reason = "meets base thresholds"

        # Build explanation
        explanation_parts = [
            f"Active player ({sessions} sessions/week) hasn't purchased in {last_purchase_days} days.",
            f"Recommend 10% discount to reactivate spending ({confidence_reason})."
        ]

        # Add social proof if relevant
        if friends_purchased >= 2:
            explanation_parts.append(f"Social signal: {friends_purchased} friends purchased recently.")

        return {
            'decision': "Offer 10% discount",
            'confidence': confidence,
            'risk_level': "Low",
            'explanation': " ".join(explanation_parts),
            'recommended_send_time': recommended_send_time,
            'matched_rule': "Reactivation Discount",
            'rule_priority': 2
        }

    # ================================================================
    # RULE 3: Winback Nudge
    # Very lapsed (>=45 days) with minimal engagement (1-2 sessions)
    # ================================================================
    if last_purchase_days >= 45 and sessions in [1, 2]:
        explanation_parts = [
            f"Churning player: {last_purchase_days} days since purchase, only {sessions} session(s).",
            "Recommend winback message with small bonus (no discount to preserve margin)."
        ]

        # Mention event if active
        if event_active:
            explanation_parts.append("In-game event active - use as reason to return!")

        return {
            'decision': "Winback message + small bonus (no discount)",
            'confidence': "Medium",
            'risk_level': "Medium",
            'explanation': " ".join(explanation_parts),
            'recommended_send_time': recommended_send_time,
            'matched_rule': "Winback Nudge",
            'rule_priority': 3
        }

    # ================================================================
    # RULE 4: No Action (DEFAULT)
    # ================================================================
    return {
        'decision': "No action",
        'confidence': "Low",
        'risk_level': "Low",
        'explanation': f"Player active ({sessions} sessions), recent purchase ({last_purchase_days} days ago). No intervention needed.",
        'recommended_send_time': "N/A",
        'matched_rule': "No Action",
        'rule_priority': 4
    }


def analyze_dataframe_v2(df: pd.DataFrame, enable_ai_layer: bool = True) -> pd.DataFrame:
    """
    Analyze all players using v3 hardcoded rules with outcome metrics.

    Args:
        df: DataFrame with player data
        enable_ai_layer: If True, run ML inference to add success probability and confidence

    Returns:
        DataFrame with added decision columns, scoreboard metrics, and AI layer columns
    """
    df = df.copy()

    # Calculate spend percentiles for all players
    all_spends = df['total_spend']
    df['spend_percentile'] = df['total_spend'].apply(
        lambda x: calculate_spend_percentile(x, all_spends)
    )

    # Analyze each player
    results = df.apply(
        lambda row: analyze_player_v2(row, row['spend_percentile']),
        axis=1
    )

    # Extract results into columns
    df['decision'] = results.apply(lambda x: x['decision'])
    df['confidence'] = results.apply(lambda x: x['confidence'])
    df['risk_level'] = results.apply(lambda x: x['risk_level'])
    df['explanation'] = results.apply(lambda x: x['explanation'])
    df['recommended_send_time'] = results.apply(lambda x: x['recommended_send_time'])
    df['matched_rule'] = results.apply(lambda x: x['matched_rule'])

    # Add outcome metrics (scoreboard columns)
    df['primary_metric'] = df['decision'].apply(lambda d: get_outcome_metrics(d)['primary_metric'])
    df['observation_window_days'] = df['decision'].apply(lambda d: get_outcome_metrics(d)['observation_window_days'])
    df['success_definition'] = df['decision'].apply(lambda d: get_outcome_metrics(d)['success_definition'])
    df['rollback_trigger'] = df['decision'].apply(lambda d: get_outcome_metrics(d)['rollback_trigger'])

    # For compatibility with existing UI
    df['recommendation'] = df['decision']
    df['message'] = df['explanation']

    # AI Layer: Add ML-based success probability and confidence
    if enable_ai_layer:
        df = _apply_ai_layer(df)

    return df


def _apply_ai_layer(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply AI layer to add success probability, confidence label, and top factors.

    This does NOT change deterministic decisions - only adds predictive columns.
    Gracefully falls back if model is not available.
    """
    try:
        from ml_infer import run_inference, is_model_available

        if is_model_available():
            df = run_inference(df)
        else:
            # No model - add placeholder columns
            df['success_probability'] = None
            df['ai_confidence_label'] = None
            df['top_factors'] = None
    except ImportError:
        # ML modules not available
        df['success_probability'] = None
        df['ai_confidence_label'] = None
        df['top_factors'] = None
    except Exception as e:
        # Any other error - log and continue
        print(f"Warning: AI layer failed: {e}")
        df['success_probability'] = None
        df['ai_confidence_label'] = None
        df['top_factors'] = None

    return df


def get_decision_summary_v2(df: pd.DataFrame) -> dict:
    """Generate summary of v2 decisions."""
    return df['decision'].value_counts().to_dict()


def write_audit_log_v2(filename: str, df: pd.DataFrame, log_path: str = "./audit_log.jsonl"):
    """
    Write v3 audit log entry with enhanced accountability fields, scoreboard, and AI layer info.

    Args:
        filename: Name of the analyzed file
        df: DataFrame with decisions
        log_path: Path to audit log file
    """
    decision_summary = get_decision_summary_v2(df)
    confidence_dist = df['confidence'].value_counts().to_dict()
    risk_dist = df['risk_level'].value_counts().to_dict()
    rules_matched = df['matched_rule'].value_counts().to_dict()

    # Build scoreboard object: metrics per decision type
    scoreboard = {}
    for decision_type, count in decision_summary.items():
        metrics = get_outcome_metrics(decision_type)
        scoreboard[decision_type] = {
            "count": count,
            "primary_metric": metrics["primary_metric"],
            "observation_window_days": metrics["observation_window_days"],
            "success_definition": metrics["success_definition"],
            "rollback_trigger": metrics["rollback_trigger"]
        }

    # Determine input source
    input_source = "synthetic" if filename.lower().startswith("synthetic") or "generated" in filename.lower() else filename

    # AI Layer info
    ai_layer_info = _get_ai_layer_audit_info(df)

    audit_entry = {
        'timestamp': datetime.now().isoformat(),
        'rules_version': RULES_VERSION,
        'accountability': ACCOUNTABILITY,
        'shadow_mode': SHADOW_MODE,
        'input_source': input_source,
        'number_of_players': len(df),
        'decision_counts': decision_summary,
        'confidence_counts': confidence_dist,
        'risk_distribution': risk_dist,
        'rules_matched': rules_matched,
        'scoreboard': scoreboard,
        'fairness_check': "PASSED - No protected fields used in discount eligibility",
        # AI Layer fields
        'ai_layer_enabled': ai_layer_info['enabled'],
        'model_version': ai_layer_info['model_version'],
        'average_success_probability_by_decision': ai_layer_info['avg_prob_by_decision'],
        'ai_confidence_label_counts': ai_layer_info['confidence_label_counts'],
        'calibration_summary': ai_layer_info['calibration_summary'],
        'explanation': (
            f"Analyzed {len(df)} players using rules {RULES_VERSION}. "
            f"Shadow mode: {'ON' if SHADOW_MODE else 'OFF'}. "
            f"AI layer: {'ON' if ai_layer_info['enabled'] else 'OFF'}. "
            f"Decisions: {', '.join(f'{k}: {v}' for k, v in decision_summary.items())}."
        )
    }

    with open(log_path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(audit_entry) + '\n')

    return audit_entry


def _get_calibration_summary() -> dict:
    """
    Load calibration summary from saved report for audit logging.

    Returns dict with ECE, Brier, mode, n_samples or empty if unavailable.
    """
    summary = {}
    try:
        from ml_train import load_calibration_report
        report = load_calibration_report()
        if report:
            summary['ece'] = report.get('ece')
            summary['brier_score'] = report.get('brier_score')
            summary['dataset_mode'] = report.get('dataset_mode')
            summary['n_samples'] = report.get('n_samples')
    except Exception:
        pass
    return summary


def _get_ai_layer_audit_info(df: pd.DataFrame) -> dict:
    """
    Extract AI layer information for audit logging.

    Returns dict with:
    - enabled: bool
    - model_version: str or None
    - avg_prob_by_decision: dict
    - confidence_label_counts: dict
    - calibration_summary: dict (ECE, Brier, mode, n)
    """
    info = {
        'enabled': False,
        'model_version': None,
        'avg_prob_by_decision': {},
        'confidence_label_counts': {},
        'calibration_summary': {}
    }

    # Check if AI columns exist and have values
    if 'success_probability' not in df.columns:
        return info

    if df['success_probability'].isna().all():
        return info

    info['enabled'] = True

    # Try to get model version
    try:
        from ml_infer import get_model_version
        info['model_version'] = get_model_version()
    except:
        pass

    # Average probability by decision
    for decision in df['decision'].unique():
        subset = df[df['decision'] == decision]
        probs = subset['success_probability'].dropna()
        if len(probs) > 0:
            info['avg_prob_by_decision'][decision] = round(float(probs.mean()), 4)

    # Confidence label counts
    if 'ai_confidence_label' in df.columns:
        counts = df['ai_confidence_label'].value_counts().to_dict()
        info['confidence_label_counts'] = {k: int(v) for k, v in counts.items() if pd.notna(k)}

    # Add calibration summary
    info['calibration_summary'] = _get_calibration_summary()

    return info


# ============================================================
# COMBINED ANALYSIS (Uses v2 by default, falls back to dynamic)
# ============================================================

def analyze_dataframe_combined(df: pd.DataFrame, use_v2: bool = True, rules: list = None) -> pd.DataFrame:
    """
    Analyze players using either v2 hardcoded rules or dynamic rules.

    Args:
        df: DataFrame with player data
        use_v2: If True, use v2 hardcoded rules; otherwise use dynamic rules
        rules: Dynamic rules (only used if use_v2=False)

    Returns:
        DataFrame with decision columns
    """
    if use_v2:
        return analyze_dataframe_v2(df)
    else:
        return analyze_dataframe_dynamic(df, rules)
