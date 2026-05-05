"""
Interactive Mode - โหมดโต้ตอบสำหรับ Hermes Trading
"""

import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from datetime import datetime

from src.hermes_agent import HermesAgent
from src.persona_manager import PersonaManager
from src.trading_workflow import TradingWorkflow
from src.persona_definitions import PERSONA_DEFINITIONS, PERSONA_REGISTRY

console = Console()


def print_banner():
    """พิมพ์ Banner"""
    banner = """
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║     🔷  HERMES SINGLE-AGENT TRADING FRAMEWORK  🔷       ║
    ║                                                           ║
    ║     One Agent • Nine Personas • Infinite Possibilities   ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """
    console.print(banner, style="bold cyan")


def show_personas():
    """แสดงรายการบทบาททั้ง 9"""
    table = Table(title="9 Personas ของ Hermes Agent", show_header=True, header_style="bold magenta")
    table.add_column("ไอคอน", style="cyan", width=6)
    table.add_column("บทบาท", style="white", width=20)
    table.add_column("ชื่อภาษาไทย", style="yellow")
    table.add_column("คำอธิบาย", style="dim")

    for key, persona in PERSONA_DEFINITIONS.items():
        table.add_row(
            persona.get("icon", "?"),
            persona.get("name", ""),
            persona.get("name_th", ""),
            persona.get("description", "")[:50]
        )

    console.print(table)


def show_workflow():
    """แสดงลำดับการทำงาน"""
    console.print("\n[bold]Workflow การทำงาน:[/bold]\n")

    phases = [
        ("Phase 1: Analysis", ["Fundamentals", "Sentiment", "News", "Technical"], "blue"),
        ("Phase 2: Research", ["Bullish", "Bearish", "Trader"], "green"),
        ("Phase 3: Decision", ["Risk Management", "Portfolio Manager"], "red")
    ]

    for phase_name, items, color in phases:
        console.print(f"[bold {color}]{phase_name}[/bold {color}]")
        for item in items:
            console.print(f"  → {item}")
        console.print()


def interactive_menu():
    """เมนูหลัก"""
    options = {
        "1": ("วิเคราะห์และตัดสินใจซื้อขาย", "analyze"),
        "2": ("ดูรายการ Personas", "personas"),
        "3": ("ดู Workflow", "workflow"),
        "4": ("สถานะระบบ", "status"),
        "5": ("ประวัติการวิเคราะห์", "history"),
        "6": ("ออก", "exit")
    }

    table = Table(title="เมนูหลัก", show_header=False)
    table.add_column("ตัวเลือก", style="cyan", width=8)
    table.add_column("รายการ", style="white")

    for key, (text, _) in options.items():
        table.add_row(key, text)

    console.print(table)
    return Prompt.ask("\n[bold]เลือก menu:[/bold]", choices=list(options.keys()), default="1")


def run_analysis_interactive():
    """รันการวิเคราะห์แบบโต้ตอบ"""
    console.print("\n[bold cyan]การวิเคราะห์และตัดสินใจซื้อขาย[/bold cyan]\n")

    # รับข้อมูลจากผู้ใช้
    ticker = Prompt.ask("[bold]Ticker Symbol[/bold]", default="NVDA").upper()
    date = Prompt.ask("[bold]วันที่ (YYYY-MM-DD)[/bold]", default=datetime.now().strftime("%Y-%m-%d"))
    depth_choice = Prompt.ask("[bold]ระดับการวิเคราะห์[/bold]", choices=["1", "2", "3"], default="2")
    dry_run = Confirm.ask("[bold]Dry Run Mode?[/bold]", default=True)

    depth_map = {"1": "Shallow", "2": "Normal", "3": "Deep"}
    console.print(f"\n[yellow]กำลังเริ่มการวิเคราะห์ {ticker}...[/yellow]")
    console.print(f"   วันที่: {date}")
    console.print(f"   ระดับ: {depth_map[depth_choice]}")
    console.print(f"   Dry Run: {'ใช่' if dry_run else 'ไม่'}\n")

    # ยืนยัน
    if not Confirm.ask("ยืนยันการเริ่มวิเคราะห์?"):
        console.print("[red]ยกเลิกการวิเคราะห์[/red]")
        return

    # เริ่มการวิเคราะห์
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:

        # Initialize
        progress.add_task(description="เริ่มต้น Hermes Agent...", total=None)
        hermes = HermesAgent()
        persona_manager = PersonaManager()
        workflow = TradingWorkflow(hermes, persona_manager)

        # Progress callback
        def callback(phase, data):
            if phase == "phase_start":
                console.print(f"\n[bold blue]→ {data['phase']}[/bold blue]")
            elif phase == "phase_complete":
                console.print(f"[green]✓ Completed:[/green] {len(data.get('completed', []))} personas")

        progress.add_task(description="กำลังวิเคราะห์...", total=None)

        # Run analysis
        result = workflow.analyze_and_trade_sync(
            ticker=ticker,
            date=date,
            depth=int(depth_choice),
            dry_run=dry_run
        )

    # แสดงผลลัพธ์
    console.print("\n" + "="*60)
    console.print("[bold]ผลลัพธ์การวิเคราะห์[/bold]")
    console.print("="*60)

    if result.get("status") == "completed":
        decision = result.get("decision", {}).get("final_decision", {})

        console.print(f"\n[bold]สถานะ:[/bold] [green]สำเร็จ[/green]")
        console.print(f"[bold]Ticker:[/bold] {result['ticker']}")
        console.print(f"[bold]การตัดสินใจ:[/bold] {decision.get('action', 'N/A')}")
        console.print(f"[bold]Decision:[/bold] {decision.get('decision', 'N/A')}")

        reasoning = decision.get('reasoning', 'ไม่มี')
        console.print(f"\n[bold]เหตุผล:[/bold]")
        console.print(f"  {reasoning[:200]}...")

        # แสดงผลลัพธ์จากแต่ละ Persona
        console.print("\n[bold]สรุปจาก Personas:[/bold]")
        state = result.get("workflow_state", {})
        for persona in state.get("completed_personas", []):
            p = PERSONA_REGISTRY.get(persona)
            if p:
                icon = p.get("icon", "?")
                name = p.get("name", persona)
                console.print(f"  {icon} {name}")
    else:
        console.print(f"\n[bold]สถานะ:[/bold] [red]ล้มเหลว[/red]")
        console.print(f"[bold]ข้อผิดพลาด:[/bold] {result.get('error', 'Unknown')}")


def main():
    """Main interactive loop"""
    print_banner()

    while True:
        choice = interactive_menu()

        if choice == "1":
            run_analysis_interactive()
        elif choice == "2":
            show_personas()
        elif choice == "3":
            show_workflow()
        elif choice == "4":
            persona_manager = PersonaManager()
            status = persona_manager.get_status()
            console.print(f"\n[bold]สถานะระบบ:[/bold]")
            console.print(f"Session ID: {status['session_id']}")
            console.print(f"Personas ทั้งหมด: {status['personas_count']}")
        elif choice == "5":
            persona_manager = PersonaManager()
            results = persona_manager.get_latest_results(limit=5)
            console.print("\n[bold]ประวัติการวิเคราะห์ล่าสุด:[/bold]")
            for key, reports in results.items():
                if reports:
                    p = PERSONA_REGISTRY.get(key)
                    icon = p.get("icon", "?") if p else "?"
                    name = p.get("name", key) if p else key
                    console.print(f"\n{icon} {name}:")
                    for r in reports[:2]:
                        console.print(f"   - {r.get('ticker', 'N/A')} @ {r.get('_meta', {}).get('timestamp', 'N/A')[:10]}")
        elif choice == "6":
            console.print("\n[cyan]ขอบคุณที่ใช้ Hermes Trading Framework![/cyan]\n")
            break

        console.print()  # Empty line


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"\n[red]Error:[/red] {e}")
