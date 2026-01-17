"""
Strategy Engine CLI

Command-line interface for running strategy evaluations.
Reads JSON snapshots and outputs JSON recommendations.
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.syntax import Syntax

from .schemas.snapshot import StrategySnapshot
from .schemas.recommendation import StrategyRecommendation
from .engine.evaluator import StrategyEvaluator
from .governance.audit_logger import AuditLogger
from .governance.shadow_mode import ShadowModeRunner


console = Console()


@click.group()
@click.version_option(version="1.0.0", prog_name="strategy-engine")
def main():
    """
    Blind Spot 3 - Strategy Ownership Engine

    A governance-first monetization strategy evaluator that produces
    deterministic recommendations without automatic execution.
    """
    pass


@main.command()
@click.argument("snapshot_file", type=click.Path(exists=True))
@click.option(
    "--output", "-o",
    type=click.Path(),
    help="Output file for recommendation JSON (default: stdout)"
)
@click.option(
    "--shadow-mode", "-s",
    is_flag=True,
    help="Run in shadow mode (simulation only)"
)
@click.option(
    "--enable-ai", "-a",
    is_flag=True,
    help="Enable AI narrative generation"
)
@click.option(
    "--ai-provider",
    type=click.Choice(["mock", "openai"]),
    default="mock",
    help="AI provider to use (default: mock). Set OPENAI_API_KEY env var for openai."
)
@click.option(
    "--pretty", "-p",
    is_flag=True,
    help="Pretty print output to console"
)
@click.option(
    "--audit-dir",
    type=click.Path(),
    default="./audit_logs",
    help="Directory for audit logs"
)
def evaluate(
    snapshot_file: str,
    output: Optional[str],
    shadow_mode: bool,
    enable_ai: bool,
    ai_provider: str,
    pretty: bool,
    audit_dir: str,
):
    """
    Evaluate a strategy snapshot and produce recommendations.

    SNAPSHOT_FILE: Path to JSON file containing StrategySnapshot
    """
    try:
        # Load snapshot
        with open(snapshot_file, "r", encoding="utf-8") as f:
            snapshot_data = json.load(f)

        snapshot = StrategySnapshot.model_validate(snapshot_data)

        # Get API key from environment if using openai provider
        ai_api_key = None
        if enable_ai and ai_provider == "openai":
            ai_api_key = os.environ.get("OPENAI_API_KEY")
            if not ai_api_key:
                console.print("[yellow]Warning: OPENAI_API_KEY not set, falling back to mock provider[/yellow]")
                ai_provider = "mock"

        # Run evaluation
        if shadow_mode:
            runner = ShadowModeRunner(
                enable_ai_narrative=enable_ai,
                ai_provider=ai_provider,
                ai_api_key=ai_api_key,
            )
            result = runner.evaluate(snapshot)
            console.print("[yellow]Running in SHADOW MODE - simulation only[/yellow]")
        else:
            evaluator = StrategyEvaluator(
                shadow_mode=False,
                enable_ai_narrative=enable_ai,
                ai_provider=ai_provider,
                ai_api_key=ai_api_key,
            )
            result = evaluator.evaluate(snapshot)

            # Persist audit logs
            audit_logger = AuditLogger(audit_dir)
            audit_logger.log_batch(evaluator.get_audit_logs())

        # Output result
        result_json = result.model_dump_json(indent=2)

        if output:
            with open(output, "w", encoding="utf-8") as f:
                f.write(result_json)
            console.print(f"[green]Recommendation written to {output}[/green]")
        elif pretty:
            _print_pretty_result(result)
        else:
            click.echo(result_json)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@main.command()
@click.argument("snapshot_file", type=click.Path(exists=True))
@click.option(
    "--iterations", "-n",
    type=int,
    default=5,
    help="Number of iterations for determinism check"
)
def validate(snapshot_file: str, iterations: int):
    """
    Validate that evaluation is deterministic for a snapshot.

    SNAPSHOT_FILE: Path to JSON file containing StrategySnapshot
    """
    try:
        with open(snapshot_file, "r", encoding="utf-8") as f:
            snapshot_data = json.load(f)

        snapshot = StrategySnapshot.model_validate(snapshot_data)

        runner = ShadowModeRunner()
        result = runner.validate_determinism(snapshot, iterations=iterations)

        if result["is_deterministic"]:
            console.print(Panel(
                f"[green]✓ Evaluation is DETERMINISTIC[/green]\n\n"
                f"Ran {iterations} iterations with identical results.\n"
                f"Health score: {result['results'][0]['health_score']:.1f}\n"
                f"Risk level: {result['results'][0]['risk_level']}\n"
                f"Anti-patterns: {len(result['results'][0]['antipatterns'])}\n"
                f"Recommendations: {len(result['results'][0]['recommendations'])}",
                title="Determinism Validation"
            ))
        else:
            console.print(Panel(
                f"[red]✗ Evaluation is NOT DETERMINISTIC[/red]\n\n"
                f"Results varied across {iterations} iterations.\n"
                f"This is a critical bug - evaluation must be deterministic.",
                title="Determinism Validation"
            ))
            sys.exit(1)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@main.command()
@click.argument("snapshot_file", type=click.Path(exists=True))
def compare(snapshot_file: str):
    """
    Compare shadow mode vs production evaluation.

    SNAPSHOT_FILE: Path to JSON file containing StrategySnapshot
    """
    try:
        with open(snapshot_file, "r", encoding="utf-8") as f:
            snapshot_data = json.load(f)

        snapshot = StrategySnapshot.model_validate(snapshot_data)

        runner = ShadowModeRunner()
        comparison = runner.compare_with_production(snapshot)

        table = Table(title="Shadow vs Production Comparison")
        table.add_column("Metric", style="cyan")
        table.add_column("Shadow", style="yellow")
        table.add_column("Production", style="green")
        table.add_column("Difference", style="magenta")

        table.add_row(
            "Health Score",
            f"{comparison['health_score']['shadow']:.1f}",
            f"{comparison['health_score']['production']:.1f}",
            f"{comparison['health_score']['difference']:+.1f}",
        )
        table.add_row(
            "Risk Level",
            comparison["risk_level"]["shadow"],
            comparison["risk_level"]["production"],
            "Changed" if comparison["risk_level"]["changed"] else "Same",
        )
        table.add_row(
            "Anti-patterns",
            str(len(comparison["antipatterns"]["shadow"])),
            str(len(comparison["antipatterns"]["production"])),
            f"+{len(comparison['antipatterns']['added'])} -{len(comparison['antipatterns']['removed'])}",
        )
        table.add_row(
            "Recommendations",
            str(len(comparison["recommendations"]["shadow"])),
            str(len(comparison["recommendations"]["production"])),
            f"+{len(comparison['recommendations']['added'])} -{len(comparison['recommendations']['removed'])}",
        )

        console.print(table)

        if comparison["antipatterns"]["added"]:
            console.print(f"\n[yellow]New anti-patterns in shadow: {comparison['antipatterns']['added']}[/yellow]")
        if comparison["antipatterns"]["removed"]:
            console.print(f"[green]Removed anti-patterns in shadow: {comparison['antipatterns']['removed']}[/green]")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@main.command()
@click.option(
    "--start-date",
    type=click.DateTime(),
    default=str(datetime.utcnow().date()),
    help="Start date for audit query"
)
@click.option(
    "--end-date",
    type=click.DateTime(),
    default=str(datetime.utcnow().date()),
    help="End date for audit query"
)
@click.option(
    "--audit-dir",
    type=click.Path(),
    default="./audit_logs",
    help="Directory containing audit logs"
)
@click.option(
    "--export",
    type=click.Path(),
    help="Export to JSON file"
)
def audit(start_date: datetime, end_date: datetime, audit_dir: str, export: Optional[str]):
    """
    Query and summarize audit logs.
    """
    try:
        audit_logger = AuditLogger(audit_dir)
        summary = audit_logger.generate_summary(start_date, end_date)

        table = Table(title=f"Audit Summary: {start_date.date()} to {end_date.date()}")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("Total Evaluations", str(summary.total_evaluations))
        table.add_row("Successful", str(summary.successful_evaluations))
        table.add_row("Failed", str(summary.failed_evaluations))
        table.add_row("Shadow Mode", str(summary.shadow_mode_evaluations))
        table.add_row("Games Evaluated", str(len(summary.games_evaluated)))
        table.add_row(
            "Avg Health Score",
            f"{summary.average_health_score:.1f}" if summary.average_health_score else "N/A"
        )
        table.add_row(
            "Avg Duration (ms)",
            f"{summary.average_evaluation_duration_ms:.1f}" if summary.average_evaluation_duration_ms else "N/A"
        )

        console.print(table)

        if summary.antipatterns_detected:
            console.print("\n[bold]Anti-patterns Detected:[/bold]")
            for pattern, count in summary.antipatterns_detected.items():
                console.print(f"  - {pattern}: {count}")

        if export:
            audit_logger.export_for_compliance(start_date, end_date, export)
            console.print(f"\n[green]Exported to {export}[/green]")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


@main.command()
def schema():
    """
    Print the StrategySnapshot input schema.
    """
    from .schemas.snapshot import StrategySnapshot
    schema_json = json.dumps(StrategySnapshot.model_json_schema(), indent=2)
    syntax = Syntax(schema_json, "json", theme="monokai", line_numbers=True)
    console.print(Panel(syntax, title="StrategySnapshot Schema"))


@main.command()
def rules():
    """
    Print the current anti-pattern rules.
    """
    from .engine.antipatterns import AntipatternDetector

    detector = AntipatternDetector()
    rules_data = detector.get_rule_definitions()

    for rule in rules_data:
        console.print(Panel(
            f"[bold]{rule['name']}[/bold]\n\n"
            f"[dim]ID:[/dim] {rule['pattern_id']}\n"
            f"[dim]Severity:[/dim] {rule['default_severity']}\n"
            f"[dim]Conditions:[/dim] {json.dumps(rule['conditions'], indent=2)}\n\n"
            f"{rule['description']}",
            title=rule['pattern_id'],
            border_style="blue"
        ))


def _print_pretty_result(result: StrategyRecommendation):
    """Print a pretty-formatted result to console."""
    # Header
    console.print(Panel(
        f"[bold]Game:[/bold] {result.game_id}\n"
        f"[bold]Evaluation ID:[/bold] {result.evaluation_id}\n"
        f"[bold]Ruleset:[/bold] v{result.ruleset_version}\n"
        f"[bold]Timestamp:[/bold] {result.timestamp.isoformat()}"
        + ("\n[yellow]⚠️ SHADOW MODE[/yellow]" if result.shadow_mode else ""),
        title="Strategy Evaluation Result"
    ))

    # Health Score
    health = result.current_posture.health_score
    if health >= 80:
        health_color = "green"
    elif health >= 60:
        health_color = "yellow"
    elif health >= 40:
        health_color = "orange3"
    else:
        health_color = "red"

    score_table = Table(title="Health Score Breakdown", show_header=True)
    score_table.add_column("Component", style="cyan")
    score_table.add_column("Score", justify="right")
    score_table.add_column("Max", justify="right")

    score_table.add_row("Retention", f"{result.current_posture.retention_score:.1f}", "25")
    score_table.add_row("Monetization", f"{result.current_posture.monetization_score:.1f}", "25")
    score_table.add_row("Trust", f"{result.current_posture.trust_score:.1f}", "25")
    score_table.add_row("Economy", f"{result.current_posture.economy_score:.1f}", "25")
    score_table.add_row(
        "[bold]Total[/bold]",
        f"[bold {health_color}]{health:.1f}[/bold {health_color}]",
        "[bold]100[/bold]"
    )

    console.print(score_table)

    # Risk and Alignment
    console.print(f"\n[bold]Risk Level:[/bold] {result.current_posture.risk_level.value.upper()}")
    console.print(f"[bold]Lifecycle Fit:[/bold] {result.current_posture.lifecycle_fit:.0f}%")
    console.print(f"[bold]Trust Alignment:[/bold] {result.current_posture.trust_alignment:.0f}%")

    # Anti-patterns
    if result.detected_antipatterns:
        console.print("\n[bold red]Detected Anti-Patterns:[/bold red]")
        for ap in result.detected_antipatterns:
            severity_color = {
                "critical": "red",
                "severe": "orange3",
                "warning": "yellow",
                "info": "blue",
            }.get(ap.severity.value, "white")
            console.print(f"  [{severity_color}]● {ap.pattern_name}[/{severity_color}] ({ap.severity.value})")
            console.print(f"    {ap.threshold_breached}")
    else:
        console.print("\n[green]✓ No anti-patterns detected[/green]")

    # Recommendations
    if result.recommendations:
        console.print("\n[bold]Recommendations:[/bold]")
        for i, rec in enumerate(result.recommendations, 1):
            priority_color = {
                "urgent": "red",
                "high": "orange3",
                "medium": "yellow",
                "low": "blue",
            }.get(rec.priority.value, "white")
            console.print(f"\n  [{priority_color}]{i}. [{rec.priority.value.upper()}][/{priority_color}] {rec.action}")
            console.print(f"     [dim]Rationale:[/dim] {rec.rationale[:100]}...")
            console.print(f"     [dim]Timeline:[/dim] {rec.suggested_timeline}")

    # Confidence
    console.print(f"\n[bold]Confidence:[/bold] {result.confidence.score:.0f}%")
    console.print(f"[dim]{result.confidence.calibration_note}[/dim]")

    # AI Narrative (if present)
    if result.ai_strategy_narrative:
        # New structured AI narrative
        narrative = result.ai_strategy_narrative
        ai_content = (
            f"[bold]Executive Summary:[/bold]\n{narrative.get('executive_summary', 'N/A')}\n\n"
            f"[bold]What This Means:[/bold]\n{narrative.get('what_this_means', 'N/A')}"
        )

        if narrative.get('recommended_questions'):
            ai_content += "\n\n[bold]Recommended Questions:[/bold]"
            for q in narrative.get('recommended_questions', []):
                ai_content += f"\n  - {q}"

        if narrative.get('safe_experiments'):
            ai_content += "\n\n[bold]Safe Experiments:[/bold]"
            for exp in narrative.get('safe_experiments', []):
                ai_content += f"\n  - {exp}"

        console.print(Panel(
            ai_content,
            title="AI Strategy Narrative",
            border_style="cyan"
        ))

        # Show AI audit info if available
        if result.ai_audit_info:
            audit = result.ai_audit_info
            console.print(
                f"[dim]AI Model: {audit.get('model_id', 'N/A')} | "
                f"Latency: {audit.get('latency_ms', 'N/A')}ms | "
                f"Validation: {'Passed' if audit.get('validation_passed') else 'Failed'}[/dim]"
            )
    elif result.ai_narrative:
        # Legacy AI narrative
        console.print(Panel(
            result.ai_narrative,
            title="AI Narrative Summary",
            border_style="dim"
        ))


if __name__ == "__main__":
    main()
