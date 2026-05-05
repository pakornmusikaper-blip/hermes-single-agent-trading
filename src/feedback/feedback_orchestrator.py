"""
FeedbackOrchestrator — Closed-Loop Feedback System

Ties together:
  TradeJournal + OutcomeTracker + WeightManager

Flow:
  1. workflow.analyze() → decision
  2. orchestrator.open_trade(decision) → TradeJournal.open_trade()
  3. OutcomeTracker.track_position() → monitors in background
  4. User/API calls orchestrator.close_trade() → closes + calibrates
  5. WeightManager.apply_outcome() → adjusts persona weights
  6. Next workflow.analyze() → reads new weights → better decisions
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# Add parent to path for imports
import sys
_project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(_project_root))

from src.feedback.trade_journal import TradeJournal
from src.feedback.outcome_tracker import OutcomeTracker
from src.feedback.weight_manager import WeightManager


class FeedbackOrchestrator:
    """
    Orchestrates the closed-loop feedback cycle:
    Open → Track → Close → Calibrate → Apply Weights
    """

    def __init__(self, workspace_dir: str = "workspaces"):
        self.workspace = Path(workspace_dir)
        self.workspace.mkdir(exist_ok=True)

        self.journal = TradeJournal(filepath=str(self.workspace / "trade_journal.json"))
        self.tracker = OutcomeTracker(state_file=str(self.workspace / "outcome_tracker.json"))
        self.weights = WeightManager(weights_file=str(self.workspace / "weights.json"))

    # -------------------------------------------------------------------------
    # Open a trade from workflow decision
    # -------------------------------------------------------------------------
    def open_trade_from_decision(self, decision: Dict[str, Any]) -> str:
        """
        Open a new trade based on portfolio manager's decision.
        
        Args:
            decision: Full decision dict from workflow with keys:
                - action: BUY/SELL/HOLD
                - ticker: symbol
                - confidence: confidence score
                - entry_price: recommended entry price
                - stop_loss: stop loss price
                - take_profit_1: first TP
                - take_profit_2: second TP
                - reasoning: decision reasoning
                - all_decision_data: full workflow result
        
        Returns:
            trade_id if opened, None if HOLD or error
        """
        action = decision.get("action", "HOLD")
        ticker = decision.get("ticker", "UNKNOWN")
        confidence = decision.get("confidence", 0.5)

        if action == "HOLD":
            logger.info(f"No trade opened for {ticker} — HOLD")
            return None

        entry_price = decision.get("entry_price")
        if not entry_price:
            logger.warning(f"No entry_price in decision for {ticker}")
            return None

        # Get stop loss and take profit
        stop_loss = decision.get("stop_loss")
        take_profit_1 = decision.get("take_profit_1")
        take_profit_2 = decision.get("take_profit_2")

        # Open trade in journal
        trade_id = self.journal.open_trade(
            ticker=ticker,
            action=action,
            entry_price=entry_price,
            confidence=confidence,
            decision_data={
                "stop_loss": stop_loss,
                "take_profit_1": take_profit_1,
                "take_profit_2": take_profit_2,
                "reasoning": decision.get("reasoning", ""),
                "all_decision_data": decision
            }
        )

        # Track position in outcome tracker
        self.tracker.track_position(
            trade_id=trade_id,
            ticker=ticker,
            entry_price=entry_price,
            stop_loss=stop_loss or (entry_price * 0.95),  # default 5% stop
            take_profit=take_profit_1 or (entry_price * 1.05)  # default 5% TP
        )

        logger.info(f"Opened trade {trade_id}: {action} {ticker} @ {entry_price}")
        return trade_id

    # -------------------------------------------------------------------------
    # Close a trade + calibrate
    # -------------------------------------------------------------------------
    def close_trade(
        self,
        trade_id: str,
        exit_price: float,
        reason: str = "MANUAL",
        predicted_correct: bool = None
    ) -> Dict[str, Any]:
        """
        Close a trade and trigger calibration.

        Args:
            trade_id: ID of trade to close
            exit_price: Actual exit price
            reason: STOP_LOSS / TAKE_PROFIT / TIME_EXIT / MANUAL
            predicted_correct: Did the AI predict correctly? 
                               If None, infer from P&L (positive=correct)

        Returns:
            Dict with: trade result, pnl, weight adjustments made
        """
        # Close in journal
        result = self.journal.close_trade(trade_id, exit_price, reason)

        # Get the trade data for calibration
        all_trades = self.journal.get_trade_history()
        trade = next((t for t in all_trades if t.get("trade_id") == trade_id), {})

        # Determine predicted_correct if not provided
        if predicted_correct is None:
            predicted_correct = result.get("pnl_percent", 0) > 0

        # actual_outcome = positive P&L = win
        actual_outcome = result.get("pnl_percent", 0) > 0

        # Apply outcome to weight manager
        adjustments = {}
        if predicted_correct is not None:
            # Use the decision data to determine which personas were involved
            decision_data = trade.get("decision_data", {})
            all_decision = decision_data.get("all_decision_data", {})

            # Build persona predictions from workflow results
            persona_predictions = self._extract_persona_predictions(all_decision)

            adjustments = self.weights.apply_outcome(
                trade_result={
                    "trade_id": trade_id,
                    "ticker": trade.get("ticker"),
                    "action": trade.get("action"),
                    "pnl_percent": result.get("pnl_percent", 0),
                    "predicted_correct": predicted_correct,
                    "actual_outcome": actual_outcome,
                    "reason": reason,
                    "persona_predictions": persona_predictions
                }
            )

        # Close in tracker
        try:
            self.tracker.close_position(trade_id, exit_price)
        except Exception:
            pass  # Tracker might not have this trade

        logger.info(
            f"Closed trade {trade_id}: {reason} @ {exit_price} | "
            f"PnL: {result.get('pnl_percent', 0):.2f}% | "
            f"Adjustments: {adjustments}"
        )

        return {
            **result,
            "trade_id": trade_id,
            "predicted_correct": predicted_correct,
            "weight_adjustments": adjustments,
            "all_decisions": trade.get("decision_data", {})
        }

    # -------------------------------------------------------------------------
    # Check open positions
    # -------------------------------------------------------------------------
    def get_open_positions(self) -> Dict[str, Any]:
        """Get all open positions with current P&L"""
        positions = self.tracker.get_open_positions()
        journal_stats = self.journal.get_journal_stats()
        weights = self.weights.get_weights()

        return {
            "open_positions": positions,
            "journal_stats": journal_stats,
            "persona_weights": weights
        }

    # -------------------------------------------------------------------------
    # Get full feedback report
    # -------------------------------------------------------------------------
    def get_feedback_report(self) -> Dict[str, Any]:
        """Get complete feedback system status"""
        return {
            "journal": self.journal.get_journal_stats(),
            "weights": self.weights.get_weight_report(),
            "open_positions": self.tracker.get_open_positions(),
            "outcome_summary": self.tracker.get_outcome_summary()
        }

    # -------------------------------------------------------------------------
    # Utility
    # -------------------------------------------------------------------------
    def _extract_persona_predictions(self, decision: Dict[str, Any]) -> Dict[str, bool]:
        """
        Extract which personas predicted correctly based on decision data.
        Returns dict of persona_name -> predicted_correct (True/False/None)
        """
        predictions = {}

        # Try to extract from trader_agent
        trader = decision.get("trader_agent", {})
        if isinstance(trader, dict):
            action = trader.get("decision", {}).get("action") if isinstance(trader.get("decision"), dict) else trader.get("decision")
            predictions["trader_agent"] = action in ("BUY", "SELL")  # If not HOLD, it made a directional prediction

        # Fundamentals
        fundamentals = decision.get("fundamentals_analyst", {})
        if isinstance(fundamentals, dict):
            score = fundamentals.get("financial_health", {}).get("score", 5)
            predictions["fundamentals_analyst"] = score >= 6

        # Sentiment
        sentiment = decision.get("sentiment_analyst", {})
        if isinstance(sentiment, dict):
            score = sentiment.get("overall_sentiment", {}).get("score", 0.5)
            predictions["sentiment_analyst"] = score >= 0.55

        return predictions

    # -------------------------------------------------------------------------
    # Reset
    # -------------------------------------------------------------------------
    def reset_weights(self):
        """Reset all persona weights to 1.0"""
        self.weights.reset_weights()
        logger.info("All persona weights reset to 1.0")
