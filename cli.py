"""
OSINT God Agent — Command Line Interface.
Rich-powered terminal for running investigations.
"""
from __future__ import annotations

import json
import sys
import time

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.markdown import Markdown
from rich import print as rprint

from config.settings import settings
from compliance.guardrails import validate_mission
from core.orchestrator import run_investigation
from reporting.report_generator import generate_report, save_report

app = typer.Typer(
    name="osint",
    help="🔍 OSINT God Agent — Autonomous Multi-Agent Intelligence System",
    no_args_is_help=True,
)
console = Console()


@app.command()
def investigate(
    mission: str = typer.Argument(..., help="Investigation mission prompt"),
    max_iterations: int = typer.Option(2, "--max-iter", "-m", help="Max gather→verify loops"),
    save: bool = typer.Option(True, "--save/--no-save", help="Save report to file"),
    output: str = typer.Option("", "--output", "-o", help="Output file path (default: reports/<id>.md)"),
):
    """
    🚀 Launch an autonomous OSINT investigation.

    Example:
        python cli.py "Investigate TechCorp before I freelance for them."
    """
    console.print()
    console.print(Panel.fit(
        "[bold cyan]🔍 OSINT GOD AGENT[/bold cyan]\n"
        "[dim]Autonomous Multi-Agent Intelligence System[/dim]",
        border_style="bright_blue",
    ))
    console.print()

    # ── Validate Mission ──
    console.print("[bold yellow]⚡ Validating mission...[/bold yellow]")
    validation = validate_mission(mission)

    if not validation.approved:
        console.print(f"[bold red]❌ MISSION BLOCKED:[/bold red] {validation.blocked_reason}")
        raise typer.Exit(1)

    if validation.warnings:
        for w in validation.warnings:
            console.print(f"[yellow]⚠️  {w}[/yellow]")
        console.print()

    console.print(f"[green]✅ Mission approved[/green] (Risk: {validation.risk_level})")
    console.print(f"[dim]Mission: {mission[:200]}[/dim]")
    console.print()

    # ── Show Module Status ──
    modules = settings.get_available_modules()
    active = [k for k, v in modules.items() if v]
    inactive = [k for k, v in modules.items() if not v]

    table = Table(title="Module Status", show_header=True)
    table.add_column("Module", style="cyan")
    table.add_column("Status", style="green")
    for m in sorted(active):
        table.add_row(m, "✅ Active")
    for m in sorted(inactive):
        table.add_row(m, "[red]⛔ No API Key[/red]")
    console.print(table)
    console.print()

    if not settings.llm_api_key:
        console.print("[bold red]❌ LLM_API_KEY not set. Cannot run investigation.[/bold red]")
        console.print("[dim]Set LLM_API_KEY in your .env file (OpenRouter or AIML API key)[/dim]")
        raise typer.Exit(1)

    # ── Run Investigation ──
    console.print("[bold cyan]🚀 Launching investigation pipeline...[/bold cyan]")
    console.print(f"[dim]Pipeline: Plan → Gather → Verify → Synthesize[/dim]")
    console.print()

    start_time = time.time()

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Running investigation...", total=None)

        try:
            final_state = run_investigation(mission)
        except Exception as e:
            progress.stop()
            console.print(f"[bold red]❌ Investigation failed: {e}[/bold red]")
            raise typer.Exit(1)

    elapsed = time.time() - start_time
    console.print()
    console.print(f"[green]✅ Investigation complete in {elapsed:.1f}s[/green]")
    console.print()

    # ── Display Scores ──
    scores = final_state.get("scores", {})
    if scores and not isinstance(scores.get("note"), str):
        score_table = Table(title="Intelligence Scores", show_header=True)
        score_table.add_column("Metric", style="cyan")
        score_table.add_column("Score", style="bold")
        for key, value in scores.items():
            color = "green" if isinstance(value, (int, float)) and value >= 70 else "yellow" if isinstance(value, (int, float)) and value >= 40 else "red"
            score_table.add_row(
                key.replace("_", " ").title(),
                f"[{color}]{value}[/{color}]"
            )
        console.print(score_table)
        console.print()

    # ── Display Report ──
    report = generate_report(final_state)
    console.print(Panel(Markdown(report[:5000]), title="📄 Intelligence Report", border_style="bright_blue"))

    # ── Save Report ──
    if save:
        filepath = output if output else None
        saved_path = save_report(final_state, filepath)
        console.print(f"\n[green]📁 Report saved to: {saved_path}[/green]")

    # ── Show Errors ──
    errors = final_state.get("errors", [])
    if errors:
        console.print(f"\n[yellow]⚠️  {len(errors)} error(s) during investigation:[/yellow]")
        for err in errors[:10]:
            console.print(f"  [dim]{err}[/dim]")


@app.command()
def status():
    """📊 Show system status and available modules."""
    console.print(Panel.fit(
        "[bold cyan]OSINT God Agent — System Status[/bold cyan]",
        border_style="bright_blue",
    ))
    console.print()

    # LLM
    llm_ok = bool(settings.llm_api_key)
    console.print(f"LLM Provider: {'[green]✅ Configured[/green]' if llm_ok else '[red]❌ Not configured[/red]'}")
    console.print(f"  Base URL: {settings.llm_base_url}")
    console.print(f"  Model: {settings.llm_model}")
    console.print()

    # Modules
    modules = settings.get_available_modules()
    table = Table(title="API Module Status")
    table.add_column("Domain", style="bold")
    table.add_column("Module", style="cyan")
    table.add_column("Status")

    for name, available in sorted(modules.items()):
        domain = name.split("_", 1)[0]
        module = name.split("_", 1)[1] if "_" in name else name
        status_str = "[green]✅ Ready[/green]" if available else "[red]⛔ Missing API Key[/red]"
        table.add_row(domain, module, status_str)

    console.print(table)

    active = sum(1 for v in modules.values() if v)
    console.print(f"\n[bold]{active}/{len(modules)} modules active[/bold]")


@app.command()
def validate(mission: str = typer.Argument(..., help="Mission prompt to validate")):
    """🛡️ Validate a mission prompt against compliance guardrails."""
    result = validate_mission(mission)
    if result.approved:
        console.print(f"[green]✅ Mission approved[/green] (Risk: {result.risk_level})")
        for w in result.warnings:
            console.print(f"  [yellow]⚠️  {w}[/yellow]")
    else:
        console.print(f"[red]❌ Mission BLOCKED[/red]")
        console.print(f"  Reason: {result.blocked_reason}")


if __name__ == "__main__":
    app()
