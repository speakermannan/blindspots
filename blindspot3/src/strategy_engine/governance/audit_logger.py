"""
Audit Logger

Persistent audit logging for governance and compliance.
All strategy evaluations are logged for traceability.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from ..schemas.audit import AuditLogEntry, AuditSummary


class AuditLogger:
    """
    Persistent audit logger for strategy evaluations.

    Logs are stored as JSON files for easy analysis and compliance review.
    Each day gets its own log file for manageable file sizes.
    """

    def __init__(self, log_dir: Optional[str] = None):
        """
        Initialize the audit logger.

        Args:
            log_dir: Directory for storing audit logs. Defaults to ./audit_logs
        """
        if log_dir is None:
            log_dir = os.path.join(os.getcwd(), "audit_logs")

        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

    def _get_log_file(self, date: datetime) -> Path:
        """Get the log file path for a specific date."""
        filename = f"audit_{date.strftime('%Y-%m-%d')}.jsonl"
        return self.log_dir / filename

    def log(self, entry: AuditLogEntry) -> None:
        """
        Append an audit log entry.

        Args:
            entry: The audit log entry to persist
        """
        log_file = self._get_log_file(entry.timestamp)

        with open(log_file, "a", encoding="utf-8") as f:
            f.write(entry.model_dump_json() + "\n")

    def log_batch(self, entries: list[AuditLogEntry]) -> None:
        """
        Log multiple entries at once.

        Args:
            entries: List of audit log entries
        """
        for entry in entries:
            self.log(entry)

    def query_by_evaluation(self, evaluation_id: str) -> list[AuditLogEntry]:
        """
        Query all logs for a specific evaluation.

        Args:
            evaluation_id: The evaluation ID to query

        Returns:
            List of matching audit log entries
        """
        entries = []

        for log_file in sorted(self.log_dir.glob("audit_*.jsonl"), reverse=True):
            with open(log_file, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        entry = AuditLogEntry.model_validate_json(line.strip())
                        if entry.evaluation_id == evaluation_id:
                            entries.append(entry)
                    except Exception:
                        continue  # Skip malformed entries

        return entries

    def query_by_game(
        self,
        game_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> list[AuditLogEntry]:
        """
        Query all logs for a specific game.

        Args:
            game_id: The game ID to query
            start_date: Optional start date filter
            end_date: Optional end date filter

        Returns:
            List of matching audit log entries
        """
        entries = []

        for log_file in sorted(self.log_dir.glob("audit_*.jsonl")):
            # Extract date from filename for quick filtering
            try:
                file_date_str = log_file.stem.replace("audit_", "")
                file_date = datetime.strptime(file_date_str, "%Y-%m-%d")

                if start_date and file_date.date() < start_date.date():
                    continue
                if end_date and file_date.date() > end_date.date():
                    continue
            except ValueError:
                continue

            with open(log_file, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        entry = AuditLogEntry.model_validate_json(line.strip())
                        if entry.game_id == game_id:
                            if start_date and entry.timestamp < start_date:
                                continue
                            if end_date and entry.timestamp > end_date:
                                continue
                            entries.append(entry)
                    except Exception:
                        continue

        return entries

    def query_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> list[AuditLogEntry]:
        """
        Query all logs within a date range.

        Args:
            start_date: Start of date range
            end_date: End of date range

        Returns:
            List of matching audit log entries
        """
        entries = []

        for log_file in sorted(self.log_dir.glob("audit_*.jsonl")):
            try:
                file_date_str = log_file.stem.replace("audit_", "")
                file_date = datetime.strptime(file_date_str, "%Y-%m-%d")

                if file_date.date() < start_date.date():
                    continue
                if file_date.date() > end_date.date():
                    continue
            except ValueError:
                continue

            with open(log_file, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        entry = AuditLogEntry.model_validate_json(line.strip())
                        if start_date <= entry.timestamp <= end_date:
                            entries.append(entry)
                    except Exception:
                        continue

        return entries

    def generate_summary(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> AuditSummary:
        """
        Generate a summary of audit logs for a time period.

        Args:
            start_date: Start of period
            end_date: End of period

        Returns:
            AuditSummary with aggregated statistics
        """
        entries = self.query_by_date_range(start_date, end_date)

        summary = AuditSummary(
            period_start=start_date,
            period_end=end_date,
        )

        health_scores = []
        durations = []
        games = set()
        rulesets = set()
        antipatterns: dict[str, int] = {}
        recommendations: dict[str, int] = {}

        for entry in entries:
            if entry.game_id:
                games.add(entry.game_id)
            if entry.ruleset_version:
                rulesets.add(entry.ruleset_version)

            action = entry.action.value

            if action == "evaluation_completed":
                summary.successful_evaluations += 1
                if entry.details.get("health_score"):
                    health_scores.append(entry.details["health_score"])
                if entry.duration_ms:
                    durations.append(entry.duration_ms)

            elif action == "evaluation_failed":
                summary.failed_evaluations += 1

            elif action == "evaluation_started":
                summary.total_evaluations += 1
                if entry.shadow_mode:
                    summary.shadow_mode_evaluations += 1

            elif action == "antipattern_detected":
                pattern_id = entry.details.get("pattern_id", "unknown")
                antipatterns[pattern_id] = antipatterns.get(pattern_id, 0) + 1

            elif action == "recommendation_generated":
                action_id = entry.details.get("action_id", "unknown")
                recommendations[action_id] = recommendations.get(action_id, 0) + 1

        summary.antipatterns_detected = antipatterns
        summary.recommendations_generated = recommendations
        summary.games_evaluated = list(games)
        summary.ruleset_versions_used = list(rulesets)

        if health_scores:
            summary.average_health_score = sum(health_scores) / len(health_scores)
        if durations:
            summary.average_evaluation_duration_ms = sum(durations) / len(durations)

        return summary

    def export_for_compliance(
        self,
        start_date: datetime,
        end_date: datetime,
        output_file: str,
    ) -> None:
        """
        Export audit logs for compliance review.

        Args:
            start_date: Start of period
            end_date: End of period
            output_file: Path to output JSON file
        """
        entries = self.query_by_date_range(start_date, end_date)
        summary = self.generate_summary(start_date, end_date)

        export_data = {
            "export_timestamp": datetime.utcnow().isoformat(),
            "period_start": start_date.isoformat(),
            "period_end": end_date.isoformat(),
            "summary": summary.model_dump(),
            "entries": [entry.model_dump() for entry in entries],
        }

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(export_data, f, indent=2, default=str)
