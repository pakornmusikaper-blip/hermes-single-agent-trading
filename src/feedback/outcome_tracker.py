"""
Outcome Tracker - Track open positions and outcomes.
Stores state in workspaces/outcome_tracker.json
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum


class PositionStatus(Enum):
    WIN = "WIN"
    LOSS = "LOSS"
    BREAK_EVEN = "BREAK_EVEN"
    OPEN = "OPEN"


class OutcomeTracker:
    """Track trading positions and their outcomes."""

    def __init__(self, state_file: str = None):
        """Initialize the outcome tracker.
        
        Args:
            state_file: Path to JSON file for persistence. 
                       Defaults to workspaces/outcome_tracker.json
        """
        if state_file is None:
            base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            state_file = os.path.join(base_path, "..", "workspaces", "outcome_tracker.json")
        self.state_file = os.path.normpath(state_file)
        self._positions: Dict[str, Dict] = {}
        self._closed_positions: List[Dict] = []
        self._load_state()

    def _load_state(self) -> None:
        """Load state from JSON file."""
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, "r") as f:
                    data = json.load(f)
                    self._positions = data.get("positions", {})
                    self._closed_positions = data.get("closed_positions", [])
            except (json.JSONDecodeError, IOError):
                self._positions = {}
                self._closed_positions = []

    def _save_state(self) -> None:
        """Save state to JSON file."""
        os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
        data = {
            "positions": self._positions,
            "closed_positions": self._closed_positions
        }
        with open(self.state_file, "w") as f:
            json.dump(data, f, indent=2, default=str)

    def _get_current_price(self, ticker: str) -> float:
        """Get current market price for a ticker.
        
        Currently uses mock prices for testing, but structure supports
        real price fetching later.
        
        Args:
            ticker: The ticker symbol
            
        Returns:
            Current price (mocked for now)
        """
        # Mock price - for testing purposes
        # In production, this would fetch real market data
        mock_prices = {
            "GLD": 230.0,
            "SLV": 28.50,
            "SPY": 510.0,
            "QQQ": 430.0,
            "AAPL": 185.0,
            "TSLA": 175.0,
        }
        return mock_prices.get(ticker, 100.0)

    def track_position(
        self,
        trade_id: str,
        ticker: str,
        entry_price: float,
        stop_loss: float,
        take_profit: float,
        entry_date: str = None
    ) -> str:
        """Track a new open position.
        
        Args:
            trade_id: Unique identifier for the trade
            ticker: The ticker symbol (e.g., 'GLD')
            entry_price: The entry price for the position
            stop_loss: Stop loss price
            take_profit: Take profit price
            entry_date: Optional entry date (defaults to now)
            
        Returns:
            The trade_id that was tracked
        """
        if entry_date is None:
            entry_date = datetime.now().isoformat()
            
        self._positions[trade_id] = {
            "trade_id": trade_id,
            "ticker": ticker,
            "entry_price": entry_price,
            "stop_loss": stop_loss,
            "take_profit": take_profit,
            "entry_date": entry_date,
            "status": PositionStatus.OPEN.value
        }
        self._save_state()
        return trade_id

    def check_position(self, trade_id: str) -> Dict[str, Any]:
        """Check the current status of a position.
        
        Args:
            trade_id: The trade identifier
            
        Returns:
            Dict containing:
                - trade_id: The trade identifier
                - ticker: The ticker symbol
                - entry_price: The entry price
                - current_price: Current market price
                - current_status: WIN/LOSS/BREAK_EVEN/OPEN
                - unrealized_pnl_percent: PnL as percentage
                - stop_loss: Stop loss level
                - take_profit: Take profit level
        """
        if trade_id not in self._positions:
            return {"error": f"Position {trade_id} not found"}
        
        position = self._positions[trade_id]
        current_price = self._get_current_price(position["ticker"])
        entry_price = position["entry_price"]
        
        # Calculate unrealized PnL percentage
        unrealized_pnl_percent = ((current_price - entry_price) / entry_price) * 100
        
        # Determine current status
        if current_price >= position["take_profit"]:
            current_status = PositionStatus.WIN.value
        elif current_price <= position["stop_loss"]:
            current_status = PositionStatus.LOSS.value
        elif abs(unrealized_pnl_percent) < 0.01:  # Within 0.01% = break even
            current_status = PositionStatus.BREAK_EVEN.value
        else:
            current_status = PositionStatus.OPEN.value
        
        return {
            "trade_id": trade_id,
            "ticker": position["ticker"],
            "entry_price": entry_price,
            "current_price": current_price,
            "current_status": current_status,
            "unrealized_pnl_percent": round(unrealized_pnl_percent, 2),
            "stop_loss": position["stop_loss"],
            "take_profit": position["take_profit"],
            "entry_date": position["entry_date"]
        }

    def close_position(self, trade_id: str, exit_price: float = None, exit_date: str = None) -> Dict[str, Any]:
        """Close a position and record the outcome.
        
        Args:
            trade_id: The trade identifier
            exit_price: The exit price (defaults to current market price)
            exit_date: The exit date (defaults to now)
            
        Returns:
            Dict with outcome details
        """
        if trade_id not in self._positions:
            return {"error": f"Position {trade_id} not found"}
        
        position = self._positions[trade_id]
        
        if exit_price is None:
            exit_price = self._get_current_price(position["ticker"])
        if exit_date is None:
            exit_date = datetime.now().isoformat()
        
        pnl_percent = ((exit_price - position["entry_price"]) / position["entry_price"]) * 100
        
        if pnl_percent > 0:
            outcome = PositionStatus.WIN.value
        elif pnl_percent < 0:
            outcome = PositionStatus.LOSS.value
        else:
            outcome = PositionStatus.BREAK_EVEN.value
        
        closed_position = {
            **position,
            "exit_price": exit_price,
            "exit_date": exit_date,
            "pnl_percent": round(pnl_percent, 2),
            "outcome": outcome
        }
        
        self._closed_positions.append(closed_position)
        del self._positions[trade_id]
        self._save_state()
        
        return closed_position

    def get_open_positions(self) -> List[Dict[str, Any]]:
        """Get all currently open positions.
        
        Returns:
            List of position dicts with current status
        """
        open_positions = []
        for trade_id in self._positions:
            status = self.check_position(trade_id)
            open_positions.append(status)
        return open_positions

    def get_outcome_summary(self) -> Dict[str, Any]:
        """Get summary of trading outcomes.
        
        Returns:
            Dict containing:
                - win_rate: Percentage of winning trades
                - avg_win: Average percentage gain on winning trades
                - avg_loss: Average percentage loss on losing trades
                - total_pnl: Sum of all PnL percentages
                - total_trades: Total number of closed trades
                - open_positions: Number of currently open positions
        """
        if not self._closed_positions:
            return {
                "win_rate": 0.0,
                "avg_win": 0.0,
                "avg_loss": 0.0,
                "total_pnl": 0.0,
                "total_trades": 0,
                "open_positions": len(self._positions)
            }
        
        wins = [t for t in self._closed_positions if t["outcome"] == PositionStatus.WIN.value]
        losses = [t for t in self._closed_positions if t["outcome"] == PositionStatus.LOSS.value]
        
        total_trades = len(self._closed_positions)
        win_count = len(wins)
        
        win_rate = (win_count / total_trades * 100) if total_trades > 0 else 0.0
        
        avg_win = sum(t["pnl_percent"] for t in wins) / len(wins) if wins else 0.0
        avg_loss = sum(abs(t["pnl_percent"]) for t in losses) / len(losses) if losses else 0.0
        
        total_pnl = sum(t["pnl_percent"] for t in self._closed_positions)
        
        return {
            "win_rate": round(win_rate, 2),
            "avg_win": round(avg_win, 2),
            "avg_loss": round(avg_loss, 2),
            "total_pnl": round(total_pnl, 2),
            "total_trades": total_trades,
            "open_positions": len(self._positions)
        }
