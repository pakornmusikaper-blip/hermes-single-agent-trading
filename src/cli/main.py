"""
Hermes Single-Agent Trading CLI
Interface สำหรับใช้งาน Hermes Trading Agent
"""

import os
import sys
import json
import click
from pathlib import Path
from datetime import datetime
from typing import Optional

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.hermes_agent import HermesAgent
from src.persona_manager import PersonaManager
from src.trading_workflow import TradingWorkflow, TradeAction
from src.persona_definitions import PERSONA_DEFINITIONS, PERSONA_REGISTRY


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """Hermes Single-Agent Trading Framework CLI"""
    pass


@cli.command()
@click.option("--ticker", "-t", required=True, help="Ticker symbol (e.g., NVDA)")
@click.option("--date", "-d", default=None, help="Analysis date (YYYY-MM-DD)")
@click.option("--depth", default=2, type=click.IntRange(1, 3), help="Research depth (1-3)")
@click.option("--dry-run", is_flag=True, help="Dry run - don't execute trade")
@click.option("--api-key", default=None, help="Hermes API Key")
@click.option("--verbose", "-v", is_flag=True, help="Verbose output")
def analyze(ticker: str, date: Optional[str], depth: int, dry_run: bool, api_key: Optional[str], verbose: bool):
    """วิเคราะห์และตัดสินใจซื้อขาย"""

    # Set API key from env if not provided
    if not api_key:
        api_key = os.getenv("HERMES_API_KEY")

    # Initialize components
    click.echo(f"Initializing Hermes Agent for {ticker}...")
    hermes = HermesAgent(api_key=api_key)
    persona_manager = PersonaManager()
    workflow = TradingWorkflow(hermes, persona_manager)

    # Progress callback
    def progress_callback(phase: str, data: dict):
        if phase == "phase_start":
            click.echo(f"\n{'='*50}")
            click.echo(f"  {data['phase']}")
            click.echo(f"{'='*50}")
        elif phase == "phase_complete":
            click.echo(f"\n[Completed] {data['completed']}")

    # Run analysis
    click.echo(f"\nStarting analysis for {ticker}...")
    result = workflow.analyze_and_trade_sync(
        ticker=ticker.upper(),
        date=date,
        depth=depth,
        dry_run=dry_run,
        callback=progress_callback if verbose else None
    )

    # Display results
    click.echo("\n" + "="*60)
    click.echo("FINAL RESULT")
    click.echo("="*60)

    if result.get("status") == "completed":
        decision = result.get("decision", {})
        click.echo(f"\nTicker: {result['ticker']}")
        click.echo(f"Date: {result['analysis_date']}")
        click.echo(f"\nDecision: {decision.get('final_decision', {}).get('action', 'UNKNOWN')}")
        click.echo(f"Status: {decision.get('final_decision', {}).get('decision', 'UNKNOWN')}")
        click.echo(f"\nReasoning:")
        reasoning = decision.get('final_decision', {}).get('reasoning', 'No reasoning provided')
        for line in reasoning.split('\n'):
            click.echo(f"  {line}")

        if verbose:
            click.echo("\n" + "-"*60)
            click.echo("WORKFLOW SUMMARY")
            click.echo("-"*60)
            state = result.get('workflow_state', {})
            click.echo(f"Completed Personas: {len(state.get('completed_personas', []))}")
            for persona in state.get('completed_personas', []):
                click.echo(f"  - {persona}")
    else:
        click.echo(f"\nStatus: FAILED")
        click.echo(f"Error: {result.get('error', 'Unknown error')}")

    # Save result
    output_file = Path(f"analysis_{ticker}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    click.echo(f"\nResult saved to: {output_file}")


@cli.command()
@click.option("--persona", "-p", help="Specific persona to view")
def personas(persona: Optional[str]):
    """แสดงรายการบทบาททั้งหมด"""
    click.echo("\n" + "="*60)
    click.echo("HERMES AGENT - 9 PERSONAS")
    click.echo("="*60 + "\n")

    if persona:
        if persona not in PERSONA_REGISTRY:
            click.echo(f"Unknown persona: {persona}")
            return
        p = PERSONA_DEFINITIONS.get(persona)
        if p:
            click.echo(f"Name: {p.get('name')} ({p.get('name_th', '')})")
            click.echo(f"Type: {p.get('type').value}")
            click.echo(f"Workspace: {p.get('workspace')}")
            click.echo(f"Description: {p.get('description')}")
            click.echo(f"\nIcon: {p.get('icon', '?')} Color: {p.get('color', '#888888')}")
    else:
        for key, p in PERSONA_DEFINITIONS.items():
            click.echo(f"{p.get('icon', '?')} [{p.get('type').value}]")
            click.echo(f"   {p.get('name')} - {p.get('name_th', '')}")
            click.echo(f"   {p.get('description')}")
            click.echo()


@cli.command()
@click.option("--ticker", "-t", help="Filter by ticker")
def history(ticker: Optional[str]):
    """แสดงประวัติการวิเคราะห์"""
    persona_manager = PersonaManager()
    results = persona_manager.get_latest_results(ticker=ticker, limit=10)

    click.echo("\n" + "="*60)
    click.echo("ANALYSIS HISTORY")
    click.echo("="*60 + "\n")

    for persona_key, reports in results.items():
        if reports:
            p = PERSONA_REGISTRY.get(persona_key)
            icon = p.get("icon", "?") if p else "?"
            name = p.get("name", persona_key) if p else persona_key
            click.echo(f"{icon} {name}:")
            for report in reports[:3]:
                ts = report.get("_meta", {}).get("timestamp", "Unknown")
                tick = report.get("ticker", "Unknown")
                click.echo(f"   [{ts}] {tick}")
            click.echo()


@cli.command()
def status():
    """แสดงสถานะปัจจุบัน"""
    persona_manager = PersonaManager()
    status = persona_manager.get_status()

    click.echo("\n" + "="*60)
    click.echo("HERMES AGENT STATUS")
    click.echo("="*60)
    click.echo(f"Session ID: {status['session_id']}")
    click.echo(f"Total Personas: {status['personas_count']}")
    click.echo()

    for key, info in status["personas"].items():
        icon = info.get("icon", "?")
        name = info.get("name", key)
        reports = info.get("reports_count", 0)
        click.echo(f"{icon} {name}")
        click.echo(f"   Workspace: {info['workspace']}")
        click.echo(f"   Reports: {reports}")
        click.echo()


@cli.command()
def workspace():
    """แสดงโครงสร้าง Workspace"""
    import os

    click.echo("\n" + "="*60)
    click.echo("WORKSPACE STRUCTURE")
    click.echo("="*60 + "\n")

    base = Path("workspaces")
    if base.exists():
        for persona_dir in sorted(base.iterdir()):
            if persona_dir.is_dir():
                reports = list(persona_dir.glob("reports/*.json"))
                click.echo(f"📁 {persona_dir.name}/")
                click.echo(f"   reports/: {len(reports)} files")
                for f in reports[:3]:
                    click.echo(f"   - {f.name}")
                if len(reports) > 3:
                    click.echo(f"   ... and {len(reports) - 3} more")
                click.echo()
    else:
        click.echo("Workspaces not created yet. Run analyze first.")


@cli.command()
@click.option("--ticker", "-t", required=True, help="Ticker symbol")
def export(ticker: str):
    """Export session results"""
    persona_manager = PersonaManager()
    output = persona_manager.export_session()
    click.echo(f"Session exported to: {output}")


def interactive_mode():
    """Interactive mode"""
    import inquirer

    click.echo("\n" + "="*60)
    click.echo("HERMES SINGLE-AGENT TRADING - INTERACTIVE MODE")
    click.echo("="*60 + "\n")

    questions = [
        inquirer.Text("ticker", message="Enter ticker symbol", validate=lambda _, x: len(x) > 0),
        inquirer.Text("date", message="Analysis date (YYYY-MM-DD, leave blank for today)", default=""),
        inquirer.List("depth", message="Research depth",
                     choices=[("Shallow (1)", 1), ("Normal (2)", 2), ("Deep (3)", 3)],
                     default=2),
        inquirer.Confirm("dry_run", message="Dry run mode?", default=True),
    ]

    answers = inquirer.prompt(questions)

    ticker = answers["ticker"]
    date = answers["date"] if answers["date"] else None
    depth = answers["depth"]
    dry_run = answers["dry_run"]

    # Run analysis
    result = run_analysis(ticker, date, depth, dry_run)

    # Display result
    click.echo("\n" + "="*60)
    click.echo("RESULT")
    click.echo("="*60)
    click.echo(json.dumps(result, indent=2, ensure_ascii=False))


def run_analysis(ticker: str, date: Optional[str], depth: int, dry_run: bool):
    """Run analysis"""
    hermes = HermesAgent()
    persona_manager = PersonaManager()
    workflow = TradingWorkflow(hermes, persona_manager)

    return workflow.analyze_and_trade_sync(
        ticker=ticker.upper(),
        date=date,
        depth=depth,
        dry_run=dry_run
    )


if __name__ == "__main__":
    cli()
