"""
Rule Versioning Manager

Manages versioned rule sets for deterministic, auditable evaluation.
Rule changes are tracked and require explicit approval.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from ..schemas.ruleset import RuleSet


class RuleVersionManager:
    """
    Manages versioned rule sets.

    Features:
    - Load/save versioned rule sets
    - Track rule changes
    - Ensure only approved rules are used
    - Support rollback to previous versions
    """

    def __init__(self, rulesets_dir: Optional[str] = None):
        """
        Initialize the rule version manager.

        Args:
            rulesets_dir: Directory containing ruleset files. Defaults to ./rulesets
        """
        if rulesets_dir is None:
            rulesets_dir = os.path.join(os.getcwd(), "rulesets")

        self.rulesets_dir = Path(rulesets_dir)
        self.rulesets_dir.mkdir(parents=True, exist_ok=True)

        self._cache: dict[str, RuleSet] = {}

    def _get_ruleset_path(self, version: str) -> Path:
        """Get the file path for a ruleset version."""
        return self.rulesets_dir / f"v{version}.json"

    def save_ruleset(self, ruleset: RuleSet) -> None:
        """
        Save a ruleset to disk.

        Args:
            ruleset: The ruleset to save

        Raises:
            ValueError: If ruleset version already exists
        """
        path = self._get_ruleset_path(ruleset.version)

        if path.exists():
            raise ValueError(
                f"Ruleset version {ruleset.version} already exists. "
                "Create a new version instead of overwriting."
            )

        with open(path, "w", encoding="utf-8") as f:
            f.write(ruleset.model_dump_json(indent=2))

        # Update cache
        self._cache[ruleset.version] = ruleset

    def load_ruleset(self, version: str) -> RuleSet:
        """
        Load a specific ruleset version.

        Args:
            version: The version to load (e.g., "1.0.0")

        Returns:
            The loaded RuleSet

        Raises:
            FileNotFoundError: If version doesn't exist
        """
        # Check cache first
        if version in self._cache:
            return self._cache[version]

        path = self._get_ruleset_path(version)

        if not path.exists():
            raise FileNotFoundError(f"Ruleset version {version} not found")

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        ruleset = RuleSet.model_validate(data)
        self._cache[version] = ruleset

        return ruleset

    def get_latest_version(self) -> Optional[str]:
        """
        Get the latest non-deprecated ruleset version.

        Returns:
            Version string or None if no rulesets exist
        """
        versions = self.list_versions()

        for version in versions:
            ruleset = self.load_ruleset(version)
            if ruleset.deprecated_at is None:
                return version

        return versions[0] if versions else None

    def list_versions(self) -> list[str]:
        """
        List all available ruleset versions, newest first.

        Returns:
            List of version strings
        """
        versions = []

        for path in self.rulesets_dir.glob("v*.json"):
            version = path.stem[1:]  # Remove 'v' prefix
            versions.append(version)

        # Sort by semantic version (newest first)
        versions.sort(key=lambda v: [int(x) for x in v.split(".")], reverse=True)

        return versions

    def deprecate_version(self, version: str, reason: str) -> None:
        """
        Mark a ruleset version as deprecated.

        Args:
            version: The version to deprecate
            reason: Reason for deprecation
        """
        ruleset = self.load_ruleset(version)

        # Create updated ruleset with deprecation
        updated_data = ruleset.model_dump()
        updated_data["deprecated_at"] = datetime.utcnow()
        updated_data["approval_notes"] = (
            f"{ruleset.approval_notes or ''}\n"
            f"DEPRECATED ({datetime.utcnow().isoformat()}): {reason}"
        ).strip()

        # Overwrite the file (deprecation is the only allowed overwrite)
        path = self._get_ruleset_path(version)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(updated_data, f, indent=2, default=str)

        # Update cache
        self._cache[version] = RuleSet.model_validate(updated_data)

    def compare_versions(
        self,
        version_a: str,
        version_b: str,
    ) -> dict:
        """
        Compare two ruleset versions.

        Args:
            version_a: First version
            version_b: Second version

        Returns:
            Dictionary describing differences
        """
        ruleset_a = self.load_ruleset(version_a)
        ruleset_b = self.load_ruleset(version_b)

        differences = {
            "version_a": version_a,
            "version_b": version_b,
            "scoring_rules": {
                "added": [],
                "removed": [],
                "modified": [],
            },
            "antipattern_rules": {
                "added": [],
                "removed": [],
                "modified": [],
            },
            "recommendation_templates": {
                "added": [],
                "removed": [],
                "modified": [],
            },
        }

        # Compare scoring rules
        rules_a = {r.rule_id: r for r in ruleset_a.scoring_rules}
        rules_b = {r.rule_id: r for r in ruleset_b.scoring_rules}

        for rule_id in set(rules_a.keys()) - set(rules_b.keys()):
            differences["scoring_rules"]["removed"].append(rule_id)

        for rule_id in set(rules_b.keys()) - set(rules_a.keys()):
            differences["scoring_rules"]["added"].append(rule_id)

        for rule_id in set(rules_a.keys()) & set(rules_b.keys()):
            if rules_a[rule_id].model_dump() != rules_b[rule_id].model_dump():
                differences["scoring_rules"]["modified"].append(rule_id)

        # Compare antipattern rules
        patterns_a = {r.pattern_id: r for r in ruleset_a.antipattern_rules}
        patterns_b = {r.pattern_id: r for r in ruleset_b.antipattern_rules}

        for pattern_id in set(patterns_a.keys()) - set(patterns_b.keys()):
            differences["antipattern_rules"]["removed"].append(pattern_id)

        for pattern_id in set(patterns_b.keys()) - set(patterns_a.keys()):
            differences["antipattern_rules"]["added"].append(pattern_id)

        for pattern_id in set(patterns_a.keys()) & set(patterns_b.keys()):
            if patterns_a[pattern_id].model_dump() != patterns_b[pattern_id].model_dump():
                differences["antipattern_rules"]["modified"].append(pattern_id)

        # Compare recommendation templates
        templates_a = {t.action_id: t for t in ruleset_a.recommendation_templates}
        templates_b = {t.action_id: t for t in ruleset_b.recommendation_templates}

        for action_id in set(templates_a.keys()) - set(templates_b.keys()):
            differences["recommendation_templates"]["removed"].append(action_id)

        for action_id in set(templates_b.keys()) - set(templates_a.keys()):
            differences["recommendation_templates"]["added"].append(action_id)

        for action_id in set(templates_a.keys()) & set(templates_b.keys()):
            if templates_a[action_id].model_dump() != templates_b[action_id].model_dump():
                differences["recommendation_templates"]["modified"].append(action_id)

        return differences

    def validate_ruleset(self, ruleset: RuleSet) -> list[str]:
        """
        Validate a ruleset for common issues.

        Args:
            ruleset: The ruleset to validate

        Returns:
            List of validation warnings/errors
        """
        issues = []

        # Check for required fields
        if not ruleset.scoring_rules:
            issues.append("No scoring rules defined")

        if not ruleset.antipattern_rules:
            issues.append("No antipattern rules defined")

        if not ruleset.recommendation_templates:
            issues.append("No recommendation templates defined")

        # Check that antipattern rules have corresponding recommendations
        antipattern_ids = {r.pattern_id for r in ruleset.antipattern_rules}
        recommended_action_ids = {
            r.recommended_action_id for r in ruleset.antipattern_rules
        }
        template_action_ids = {t.action_id for t in ruleset.recommendation_templates}

        missing_templates = recommended_action_ids - template_action_ids
        if missing_templates:
            issues.append(
                f"Missing recommendation templates for: {missing_templates}"
            )

        # Check archetype baselines
        expected_archetypes = {"hypercasual", "casual", "midcore", "hardcore"}
        if set(ruleset.archetype_baselines.keys()) != expected_archetypes:
            issues.append(
                f"Archetype baselines incomplete. Expected: {expected_archetypes}"
            )

        # Check version format
        try:
            parts = ruleset.version.split(".")
            if len(parts) != 3 or not all(p.isdigit() for p in parts):
                issues.append(f"Invalid version format: {ruleset.version}")
        except Exception:
            issues.append(f"Invalid version format: {ruleset.version}")

        return issues
