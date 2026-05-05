"""
Trading Workflow - การประสานงาน 10 บทบาทในกระบวนการซื้อขาย
"""

import asyncio
import json
from typing import Dict, Any, Optional, List, Callable
from datetime import datetime
from pathlib import Path
import logging
from dataclasses import dataclass, field
from enum import Enum

from .hermes_agent import HermesAgent
from .persona_manager import PersonaManager
from .persona_definitions import (
    PERSONA_REGISTRY,
    WORKFLOW_ORDER,
    PersonaType,
    PERSONA_DEFINITIONS
)

logger = logging.getLogger(__name__)


class TradeAction(Enum):
    """การดำเนินการซื้อขาย"""
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"
    REDUCE = "REDUCE"
    CLOSE = "CLOSE"


@dataclass
class WorkflowState:
    """สถานะของ Workflow"""
    ticker: str
    analysis_date: str
    depth: int = 2
    current_phase: int = 0
    completed_personas: List[str] = field(default_factory=list)
    results: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    started_at: datetime = field(default_factory=datetime.now)
    finished_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ticker": self.ticker,
            "analysis_date": self.analysis_date,
            "depth": self.depth,
            "current_phase": self.current_phase,
            "completed_personas": self.completed_personas,
            "results": self.results,
            "errors": self.errors,
            "started_at": self.started_at.isoformat(),
            "finished_at": self.finished_at.isoformat() if self.finished_at else None
        }


class TradingWorkflow:
    """
    Trading Workflow - ประสานงาน Hermes Agent สวมบทบาท 10 แบบ

    กระบวนการทำงาน (SEQUENTIAL - Hermes 1 ตัวสวมบทบาท):
    1. Analysis Phase: Fundamentals → Sentiment → News → Technical
    2. Research Phase: Bullish → Bearish → Trader
    3. Decision Phase: Risk Management → Portfolio Manager
    4. Calibration Phase: Calibration Tracker

    หมายเหตุ: ทุก phase ทำงาน SEQUENTIALLY เพราะ Hermes ตัวเดียวต้องสลับบทบาท
    """

    def __init__(
        self,
        hermes: HermesAgent,
        persona_manager: PersonaManager,
        max_debate_rounds: int = 2,
        save_intermediate: bool = True
    ):
        """
        Initialize Trading Workflow

        Args:
            hermes: Hermes Agent instance (1 agent สวมหลายบทบาท)
            persona_manager: Persona Manager instance
            max_debate_rounds: Maximum debate rounds between Bullish/Bearish
            save_intermediate: Save intermediate results
        """
        self.hermes = hermes
        self.persona_manager = persona_manager
        self.max_debate_rounds = max_debate_rounds
        self.save_intermediate = save_intermediate

        # Current workflow state
        self.current_state: Optional[WorkflowState] = None

    async def analyze_and_trade(
        self,
        ticker: str,
        date: str = None,
        depth: int = 2,
        dry_run: bool = False,
        callback: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """
        Main entry point - วิเคราะห์และตัดสินใจซื้อขาย

        Args:
            ticker: Ticker symbol (e.g., "NVDA")
            date: Analysis date (YYYY-MM-DD)
            depth: Research depth (1-3)
            dry_run: Don't actually execute trade
            callback: Progress callback function

        Returns:
            Final decision and all analysis results
        """
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")

        # Validate ticker
        if not ticker or not isinstance(ticker, str):
            raise ValueError("Invalid ticker symbol")

        # Initialize workflow state
        self.current_state = WorkflowState(
            ticker=ticker.upper(),
            analysis_date=date,
            depth=depth
        )

        logger.info(f"Starting workflow for {self.current_state.ticker} on {date}")

        if callback:
            callback("started", {"ticker": self.current_state.ticker, "date": date})

        try:
            # Phase 1: Analysis (4 analysts)
            await self._phase_analysis(callback)

            # Phase 2: Research & Debate (Bullish/Bearish/Trader)
            await self._phase_research(callback)

            # Phase 3: Risk & Decision (Risk Management/Portfolio Manager)
            final_decision = await self._phase_decision(callback)

            # Phase 4: Calibration & Tracking (Calibration Tracker)
            calibration_result = await self._phase_calibration(callback)

            # Mark as finished
            self.current_state.finished_at = datetime.now()

            result = {
                "status": "completed",
                "ticker": self.current_state.ticker,
                "analysis_date": date,
                "decision": final_decision,
                "calibration": calibration_result,
                "workflow_state": self.current_state.to_dict(),
                "dry_run": dry_run,
                "completed_at": datetime.now().isoformat()
            }

            if callback:
                callback("completed", result)

            return result

        except Exception as e:
            logger.error(f"Workflow failed: {e}", exc_info=True)
            self.current_state.errors.append(str(e))
            return {
                "status": "failed",
                "ticker": self.current_state.ticker,
                "error": str(e),
                "workflow_state": self.current_state.to_dict(),
                "completed_at": datetime.now().isoformat()
            }

    def analyze_and_trade_sync(
        self,
        ticker: str,
        date: str = None,
        depth: int = 2,
        dry_run: bool = False,
        callback: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """Synchronous version - convenience wrapper"""
        return asyncio.run(self.analyze_and_trade(ticker, date, depth, dry_run, callback))

    async def _phase_analysis(
        self,
        callback: Optional[Callable] = None
    ) -> None:
        """
        Phase 1: Run all 4 analysts

        CRITICAL: Run SEQUENTIALLY because Hermes is a SINGLE agent
        that switches personas. Parallel execution would cause conflicts.
        """
        phase_name = "Analysis Phase"
        analysts = [
            PersonaType.FUNDAMENTALS_ANALYST,
            PersonaType.SENTIMENT_ANALYST,
            PersonaType.NEWS_ANALYST,
            PersonaType.TECHNICAL_ANALYST
        ]

        logger.info(f"Starting {phase_name} - {len(analysts)} analysts")
        self.current_state.current_phase = 1

        if callback:
            callback("phase_start", {
                "phase": phase_name,
                "phase_num": 1,
                "personas": [p.value for p in analysts]
            })

        # Run analysts SEQUENTIALLY - Hermes switches persona each time
        for i, analyst in enumerate(analysts):
            try:
                logger.info(f"[Phase 1.{i+1}/{len(analysts)}] Running: {analyst.value}")
                result = await self._run_persona(analyst, self.current_state.ticker)
                self.current_state.results[analyst.value] = result
                self.current_state.completed_personas.append(analyst.value)

                if callback:
                    callback("persona_complete", {
                        "phase": phase_name,
                        "persona": analyst.value,
                        "progress": f"{i+1}/{len(analysts)}"
                    })

            except Exception as e:
                logger.error(f"[Phase 1.{i+1}/{len(analysts)}] {analyst.value} failed: {e}")
                self.current_state.errors.append(f"{analyst.value}: {str(e)}")
                # Store error result but continue workflow
                self.current_state.results[analyst.value] = {
                    "status": "error",
                    "error": str(e),
                    "persona": analyst.value
                }

        logger.info(f"Phase 1 completed: {len(self.current_state.completed_personas)}/4 analysts")

        if callback:
            callback("phase_complete", {
                "phase": phase_name,
                "completed": self.current_state.completed_personas,
                "errors": self.current_state.errors
            })

    async def _phase_research(
        self,
        callback: Optional[Callable] = None
    ) -> None:
        """
        Phase 2: Bullish Researcher, Bearish Researcher, and Trader Agent

        CRITICAL: Run SEQUENTIALLY for same reason as Phase 1
        """
        phase_name = "Research Phase"
        personas = [
            PersonaType.BULLISH_RESEARCHER,
            PersonaType.BEARISH_RESEARCHER,
            PersonaType.TRADER_AGENT
        ]

        logger.info(f"Starting {phase_name}")
        self.current_state.current_phase = 2

        if callback:
            callback("phase_start", {
                "phase": phase_name,
                "phase_num": 2,
                "personas": [p.value for p in personas]
            })

        # Build initial context from Phase 1 results
        analyst_results = {
            k: v for k, v in self.current_state.results.items()
            if k.endswith("_analyst")
        }

        context = {"analyst_results": analyst_results}

        # Run personas SEQUENTIALLY
        for i, persona in enumerate(personas):
            try:
                logger.info(f"[Phase 2.{i+1}/{len(personas)}] Running: {persona.value}")

                # Provide context to all personas in this phase
                result = await self._run_persona(
                    persona,
                    self.current_state.ticker,
                    context=context
                )

                self.current_state.results[persona.value] = result
                self.current_state.completed_personas.append(persona.value)

                # Update context for next persona
                context[persona.value] = result

                if callback:
                    callback("persona_complete", {
                        "phase": phase_name,
                        "persona": persona.value,
                        "progress": f"{i+1}/{len(personas)}"
                    })

            except Exception as e:
                logger.error(f"[Phase 2.{i+1}/{len(personas)}] {persona.value} failed: {e}")
                self.current_state.errors.append(f"{persona.value}: {str(e)}")
                self.current_state.results[persona.value] = {
                    "status": "error",
                    "error": str(e),
                    "persona": persona.value
                }

        logger.info(f"Phase 2 completed: {len([p for p in self.current_state.completed_personas if p in ['bullish_researcher', 'bearish_researcher', 'trader_agent']])}/3 personas")

        if callback:
            callback("phase_complete", {
                "phase": phase_name,
                "completed": self.current_state.completed_personas,
                "errors": self.current_state.errors
            })

    async def _phase_decision(
        self,
        callback: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """
        Phase 3: Risk Management and Portfolio Manager

        CRITICAL: Run SEQUENTIALLY for same reason as Phase 1 & 2
        """
        phase_name = "Decision Phase"
        personas = [
            PersonaType.RISK_MANAGEMENT,
            PersonaType.PORTFOLIO_MANAGER
        ]

        logger.info(f"Starting {phase_name}")
        self.current_state.current_phase = 3

        if callback:
            callback("phase_start", {
                "phase": phase_name,
                "phase_num": 3,
                "personas": [p.value for p in personas]
            })

        # Build full context from all previous results
        full_context = {
            "all_results": self.current_state.results,
            "trader_decision": self.current_state.results.get("trader_agent", {})
        }

        # Run personas SEQUENTIALLY
        for i, persona in enumerate(personas):
            try:
                logger.info(f"[Phase 3.{i+1}/{len(personas)}] Running: {persona.value}")

                result = await self._run_persona(
                    persona,
                    self.current_state.ticker,
                    context=full_context
                )

                self.current_state.results[persona.value] = result
                self.current_state.completed_personas.append(persona.value)

                # Update context for Portfolio Manager
                if persona == PersonaType.RISK_MANAGEMENT:
                    full_context["risk_assessment"] = result

                if callback:
                    callback("persona_complete", {
                        "phase": phase_name,
                        "persona": persona.value,
                        "progress": f"{i+1}/{len(personas)}"
                    })

            except Exception as e:
                logger.error(f"[Phase 3.{i+1}/{len(personas)}] {persona.value} failed: {e}")
                self.current_state.errors.append(f"{persona.value}: {str(e)}")
                self.current_state.results[persona.value] = {
                    "status": "error",
                    "error": str(e),
                    "persona": persona.value
                }

        # Get final decision from Portfolio Manager
        final_decision = self.current_state.results.get("portfolio_manager", {})

        logger.info(f"Phase 3 completed - Final decision: {final_decision.get('final_decision', {}).get('action', 'UNKNOWN')}")

        if callback:
            callback("phase_complete", {
                "phase": phase_name,
                "final_decision": final_decision,
                "completed": self.current_state.completed_personas
            })

        return final_decision

    async def _phase_calibration(
        self,
        callback: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """
        Phase 4: Calibration Tracker

        ติดตามผลลัพธ์และปรับปรุงความแม่นยำของทีม
        """
        phase_name = "Calibration Phase"
        persona = PersonaType.CALIBRATION_TRACKER

        logger.info(f"Starting {phase_name}")
        self.current_state.current_phase = 4

        if callback:
            callback("phase_start", {
                "phase": phase_name,
                "phase_num": 4,
                "personas": [persona.value]
            })

        # Build full context from all previous phases
        full_context = {
            "all_results": self.current_state.results,
            "portfolio_decision": self.current_state.results.get("portfolio_manager", {}),
            "risk_assessment": self.current_state.results.get("risk_management", {}),
            "trader_decision": self.current_state.results.get("trader_agent", {}),
            "analyst_results": {
                k: v for k, v in self.current_state.results.items()
                if "_analyst" in k
            },
            "research_results": {
                "bullish": self.current_state.results.get("bullish_researcher", {}),
                "bearish": self.current_state.results.get("bearish_researcher", {})
            }
        }

        try:
            logger.info(f"[Phase 4] Running: {persona.value}")

            result = await self._run_persona(
                persona,
                self.current_state.ticker,
                context=full_context
            )

            self.current_state.results[persona.value] = result
            self.current_state.completed_personas.append(persona.value)

            if callback:
                callback("persona_complete", {
                    "phase": phase_name,
                    "persona": persona.value,
                    "progress": "1/1"
                })

        except Exception as e:
            logger.error(f"[Phase 4] {persona.value} failed: {e}")
            self.current_state.errors.append(f"{persona.value}: {str(e)}")
            result = {
                "status": "error",
                "error": str(e),
                "persona": persona.value
            }

        logger.info(f"Phase 4 completed - Calibration tracking")

        if callback:
            callback("phase_complete", {
                "phase": phase_name,
                "calibration_result": result,
                "completed": self.current_state.completed_personas
            })

        return result

    async def _run_persona(
        self,
        persona_type: PersonaType,
        ticker: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Run a single persona with Hermes Agent

        This is where Hermes SWITCHES to the specified persona.

        Args:
            persona_type: Type of persona to run
            ticker: Ticker symbol
            context: Additional context for this persona

        Returns:
            Persona analysis result
        """
        # Validate inputs
        if not ticker:
            raise ValueError("Ticker is required")

        # Get persona definition
        persona = self.persona_manager.get_persona(persona_type.value)
        if not persona:
            raise ValueError(f"Unknown persona: {persona_type}")

        # CRITICAL: Switch Hermes to this persona
        self.hermes.set_persona(persona)

        # Build prompt
        prompt = self._build_prompt(persona_type, ticker)

        # Build context with all necessary data
        full_context = {
            "ticker": ticker,
            "analysis_date": self.current_state.analysis_date,
            "depth": self.current_state.depth,
        }

        # Add provided context
        if context:
            full_context.update(context)

        # Execute with Hermes (in this persona's role)
        response = await self.hermes.think(
            prompt=prompt,
            context=full_context
        )

        # Parse response
        result = self._parse_response(response, persona_type)

        # Save to workspace
        if self.save_intermediate:
            try:
                self.persona_manager.save_result(
                    persona_type.value,
                    result,
                    filename=f"{ticker}_{self.current_state.analysis_date}.json"
                )
            except Exception as e:
                logger.warning(f"Failed to save result to workspace: {e}")

        return result

    def _build_prompt(self, persona_type: PersonaType, ticker: str) -> str:
        """Build prompt for persona based on type"""
        prompts = {
            PersonaType.FUNDAMENTALS_ANALYST: f"Analyze fundamentals for {ticker}",
            PersonaType.SENTIMENT_ANALYST: f"Analyze sentiment for {ticker}",
            PersonaType.NEWS_ANALYST: f"Analyze news and macro for {ticker}",
            PersonaType.TECHNICAL_ANALYST: f"Analyze technical indicators for {ticker}",
            PersonaType.BULLISH_RESEARCHER: f"Research bullish case for {ticker}",
            PersonaType.BEARISH_RESEARCHER: f"Research bearish case for {ticker}",
            PersonaType.TRADER_AGENT: f"Make trading decision for {ticker}",
            PersonaType.RISK_MANAGEMENT: f"Assess risk for {ticker}",
            PersonaType.PORTFOLIO_MANAGER: f"Final decision for {ticker}"
        }

        return prompts.get(persona_type, f"Analyze {ticker}")

    def _parse_response(
        self,
        response: Dict[str, Any],
        persona_type: PersonaType
    ) -> Dict[str, Any]:
        """Parse and structure persona response"""
        content = response.get("content", "")

        # Strip <think>...</think> blocks (MiniMax emits reasoning before JSON)
        import re
        content = re.sub(r'<think>.*?</think>', '', content, flags=re.DOTALL).strip()
        # Strip markdown code blocks (```json ... ```)
        content = re.sub(r'^```json\s*', '', content).strip()
        content = re.sub(r'^```\s*', '', content).strip()
        content = re.sub(r'\s*```$', '', content).strip()

        if not content:
            logger.warning(f"Empty response from persona {persona_type.value}")
            return {
                "status": "warning",
                "message": "Empty response",
                "persona": persona_type.value
            }

        # Try to parse as JSON
        try:
            # Sanitize: remove control characters except newlines/tabs
            import re
            content = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', content)
            result = json.loads(content)
            # Ensure ticker and date are in result
            if "ticker" not in result:
                result["ticker"] = self.current_state.ticker
            if "analysis_date" not in result:
                result["analysis_date"] = self.current_state.analysis_date
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON from {persona_type.value}: {e}")
            # Wrap non-JSON response
            result = {
                "persona": persona_type.value,
                "ticker": self.current_state.ticker,
                "analysis_date": self.current_state.analysis_date,
                "raw_content": content,
                "status": "completed_with_warning",
                "parse_error": str(e)
            }

        # Add metadata
        if "_response_meta" not in result:
            result["_response_meta"] = {}
        result["_response_meta"].update({
            "persona_type": persona_type.value,
            "timestamp": datetime.now().isoformat(),
            "model_used": response.get("metadata", {}).get("model", "unknown"),
            "provider": response.get("metadata", {}).get("provider", "unknown")
        })

        return result

    def get_progress(self) -> Dict[str, Any]:
        """Get current workflow progress"""
        if not self.current_state:
            return {"status": "not_started"}

        total_personas = len(WORKFLOW_ORDER)
        completed = len(self.current_state.completed_personas)

        return {
            "ticker": self.current_state.ticker,
            "progress_percent": round((completed / total_personas) * 100, 1),
            "completed": completed,
            "total": total_personas,
            "completed_personas": self.current_state.completed_personas,
            "current_phase": self.current_state.current_phase,
            "phase_names": ["", "Analysis", "Research", "Decision"],
            "errors": self.current_state.errors,
            "elapsed_seconds": (datetime.now() - self.current_state.started_at).total_seconds()
        }

    def get_results(self) -> Dict[str, Any]:
        """Get all results from current workflow"""
        if not self.current_state:
            return {}

        return {
            "workflow_state": self.current_state.to_dict(),
            "all_results": self.current_state.results
        }

    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the workflow results"""
        if not self.current_state:
            return {}

        summary = {
            "ticker": self.current_state.ticker,
            "analysis_date": self.current_state.analysis_date,
            "total_personas_run": len(self.current_state.completed_personas),
            "errors_count": len(self.current_state.errors),
            "results": {}
        }

        # Summarize each persona's result
        for persona_key, result in self.current_state.results.items():
            if isinstance(result, dict):
                status = result.get("status", "unknown")
                if status == "error":
                    summary["results"][persona_key] = {"status": "error", "error": result.get("error")}
                else:
                    summary["results"][persona_key] = {"status": "ok"}

        # Get final decision
        pm_result = self.current_state.results.get("portfolio_manager", {})
        if pm_result:
            final = pm_result.get("final_decision", {})
            summary["final_decision"] = final.get("action", "UNKNOWN")
            summary["final_reasoning"] = final.get("reasoning", "")

        return summary


# Convenience function for quick usage
def run_trading_analysis(
    ticker: str,
    api_key: Optional[str] = None,
    date: Optional[str] = None,
    depth: int = 2
) -> Dict[str, Any]:
    """
    Quick function to run trading analysis

    This is a convenience wrapper that creates all necessary objects
    and runs the complete workflow.

    Args:
        ticker: Ticker symbol
        api_key: API key for LLM (optional - uses env vars if not provided)
        date: Analysis date (YYYY-MM-DD)
        depth: Research depth (1-3)

    Returns:
        Analysis results with final decision
    """
    from .hermes_agent import HermesAgent

    # Initialize
    hermes = HermesAgent(api_key=api_key)
    persona_manager = PersonaManager()

    # Create workflow
    workflow = TradingWorkflow(hermes, persona_manager)

    # Run analysis
    return workflow.analyze_and_trade_sync(
        ticker=ticker,
        date=date,
        depth=depth
    )


# CLI-friendly entry point
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python trading_workflow.py <TICKER> [DATE] [DEPTH]")
        print("Example: python trading_workflow.py NVDA 2026-01-15 2")
        sys.exit(1)

    ticker = sys.argv[1]
    date = sys.argv[2] if len(sys.argv) > 2 else None
    depth = int(sys.argv[3]) if len(sys.argv) > 3 else 2

    result = run_trading_analysis(ticker, date=date, depth=depth)
    print(json.dumps(result, indent=2, ensure_ascii=False))