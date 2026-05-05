"""
Example Usage - ตัวอย่างการใช้งาน Hermes Single-Agent Trading Framework
"""

import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.hermes_agent import HermesAgent
from src.persona_manager import PersonaManager
from src.trading_workflow import TradingWorkflow


def example_basic_usage():
    """ตัวอย่างการใช้งานพื้นฐาน"""
    print("=" * 60)
    print("ตัวอย่างที่ 1: การใช้งานพื้นฐาน")
    print("=" * 60)

    # 1. สร้าง Hermes Agent
    hermes = HermesAgent()
    print(f"Provider: {hermes.llm_provider.value}")
    print(f"Mock Mode: {hermes.mock_mode}")

    # 2. สร้าง Persona Manager
    persona_manager = PersonaManager()

    # 3. ดูบทบาททั้ง 9
    personas = persona_manager.get_all_personas()
    print(f"\nมีบทบาททั้งหมด {len(personas)} บทบาท:")
    for key, persona in personas.items():
        icon = persona.get("icon", "?")
        name = persona.get("name", key)
        print(f"  {icon} {name}")

    # 4. สร้าง Workflow
    workflow = TradingWorkflow(hermes, persona_manager)

    # 5. รันการวิเคราะห์
    print("\nกำลังวิเคราะห์ NVDA...")
    result = workflow.analyze_and_trade_sync(
        ticker="NVDA",
        date="2026-01-15",
        depth=2
    )

    # 6. แสดงผล
    print(f"\nสถานะ: {result.get('status')}")
    print(f"Ticker: {result.get('ticker')}")

    # Extract decision properly from portfolio_manager result
    # Structure: result["decision"] = portfolio_manager_result
    #            portfolio_manager_result["final_decision"]["decision"] = "BUY"
    decision = result.get("decision", {})
    if isinstance(decision, dict):
        # Check for nested final_decision
        final_dec = decision.get("final_decision", {})
        if final_dec:
            action = final_dec.get("decision", final_dec.get("action", "N/A"))
            reasoning = final_dec.get("reasoning", "N/A")
        else:
            # Direct structure
            action = decision.get("decision", decision.get("action", "N/A"))
            reasoning = decision.get("reasoning", "N/A")
        print(f"การตัดสินใจ: {action}")
        if reasoning and reasoning != "N/A":
            reasoning_str = str(reasoning)[:100] if len(str(reasoning)) > 100 else str(reasoning)
            print(f"เหตุผล: {reasoning_str}...")

    return result


def example_progress_callback():
    """ตัวอย่างการใช้ callback เพื่อติดตามความคืบหน้า"""
    print("\n" + "=" * 60)
    print("ตัวอย่างที่ 2: การติดตามความคืบหน้า")
    print("=" * 60)

    def progress_callback(event: str, data: dict):
        if event == "phase_start":
            print(f"\n📊 เริ่ม {data.get('phase')}")
        elif event == "persona_complete":
            print(f"   ✓ {data.get('persona')} ({data.get('progress')})")
        elif event == "phase_complete":
            print(f"   เสร็จสิ้น {data.get('phase')}")
        elif event == "completed":
            print(f"\n✅ เสร็จสมบูรณ์: {data.get('status')}")

    hermes = HermesAgent()
    persona_manager = PersonaManager()
    workflow = TradingWorkflow(hermes, persona_manager)

    result = workflow.analyze_and_trade_sync(
        ticker="TSLA",
        date="2026-01-15",
        depth=1,  # Shallow for faster testing
        callback=progress_callback
    )

    return result


def example_single_persona():
    """ตัวอย่างการใช้งานบทบาทเดียว"""
    print("\n" + "=" * 60)
    print("ตัวอย่างที่ 3: การใช้บทบาทเดียว")
    print("=" * 60)

    from src.persona_definitions import PersonaType

    hermes = HermesAgent()
    persona_manager = PersonaManager()

    # สวมบทบาท Fundamentals Analyst
    persona = persona_manager.get_persona("fundamentals_analyst")
    hermes.set_persona(persona)

    # วิเคราะห์
    result = hermes.think_sync(
        prompt="Analyze fundamentals for NVDA",
        context={"ticker": "NVDA", "analysis_date": "2026-01-15"}
    )

    print(f"\nผลลัพธ์จาก {persona.get('name')}:")
    print(f"Model: {result.get('metadata', {}).get('model')}")
    print(f"Content length: {len(result.get('content', ''))} chars")

    return result


def example_agent_state():
    """ตัวอย่างการดูสถานะ Agent"""
    print("\n" + "=" * 60)
    print("ตัวอย่างที่ 4: การดูสถานะ Agent")
    print("=" * 60)

    hermes = HermesAgent()
    persona_manager = PersonaManager()

    # ดูสถานะเริ่มต้น
    print("\nสถานะเริ่มต้น:")
    state = hermes.get_current_state()
    for key, value in state.items():
        print(f"  {key}: {value}")

    # สวมบทบาท
    persona = persona_manager.get_persona("technical_analyst")
    hermes.set_persona(persona)

    # ดูสถานะหลังสวมบทบาท
    print("\nสถานะหลังสวมบทบาท:")
    state = hermes.get_current_state()
    print(f"  current_persona: {state.get('current_persona')}")
    print(f"  current_workspace: {state.get('current_workspace')}")


def example_workflow_summary():
    """ตัวอย่างการดูสรุปผล workflow"""
    print("\n" + "=" * 60)
    print("ตัวอย่างที่ 5: การดูสรุปผล Workflow")
    print("=" * 60)

    hermes = HermesAgent()
    persona_manager = PersonaManager()
    workflow = TradingWorkflow(hermes, persona_manager)

    # รัน workflow
    result = workflow.analyze_and_trade_sync(
        ticker="AAPL",
        date="2026-01-15",
        depth=1
    )

    # ดูสรุป
    summary = workflow.get_summary()
    print(f"\nสรุปการวิเคราะห์ {summary.get('ticker')}:")
    print(f"  บทบาทที่รัน: {summary.get('total_personas_run')}")
    print(f"  ข้อผิดพลาด: {summary.get('errors_count')}")
    print(f"  การตัดสินใจ: {summary.get('final_decision')}")


def main():
    """Run all examples"""
    print("\n" + "=" * 70)
    print("HERMES SINGLE-AGENT TRADING FRAMEWORK - EXAMPLES")
    print("=" * 70)

    try:
        example_basic_usage()
        example_progress_callback()
        example_single_persona()
        example_agent_state()
        example_workflow_summary()

        print("\n" + "=" * 70)
        print("✅ ตัวอย่างทั้งหมดเสร็จสมบูรณ์!")
        print("=" * 70)

    except Exception as e:
        print(f"\n❌ เกิดข้อผิดพลาด: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()