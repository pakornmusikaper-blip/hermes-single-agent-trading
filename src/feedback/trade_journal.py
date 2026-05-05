"""Persistent trade journal for tracking trading activity."""

import json
import uuid
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
from pathlib import Path


class TradeStatus(Enum):
    """Trade status states."""
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"


@dataclass
class Trade:
    """Trade record with all relevant fields."""
    trade_id: str
    ticker: str
    date: str
    action: str
    entry_price: float
    exit_price: float | None
    exit_reason: str | None
    pnl_percent: float | None
    pnl_absolute: float | None
    holding_days: int | None
    confidence: float
    decision_data: dict
    status: str
    opened_at: str
    closed_at: str | None


class TradeJournal:
    """Persistent trade journal that stores trades as JSON."""

    def __init__(self, filepath: str | None = None):
        """Initialize the trade journal.
        
        Args:
            filepath: Path to JSON file. Defaults to workspaces/trade_journal.json
                     relative to project root.
        """
        if filepath is None:
            project_root = Path(__file__).parent.parent.parent
            filepath = project_root / "workspaces" / "trade_journal.json"
        self.filepath = Path(filepath)
        self.trades: list[Trade] = []
        self.load()

    def _generate_trade_id(self) -> str:
        """Generate a unique trade ID."""
        return str(uuid.uuid4())[:8].upper()

    def _calculate_pnl(self, entry_price: float, exit_price: float, action: str) -> tuple[float, float]:
        """Calculate PnL percentage and absolute value.
        
        Args:
            entry_price: Entry price of the trade.
            exit_price: Exit price of the trade.
            action: BUY or SELL.
            
        Returns:
            Tuple of (pnl_percent, pnl_absolute).
        """
        if action.upper() == "BUY":
            pnl_percent = ((exit_price - entry_price) / entry_price) * 100
        else:  # SELL
            pnl_percent = ((entry_price - exit_price) / entry_price) * 100
        
        pnl_absolute = exit_price - entry_price
        return round(pnl_percent, 2), round(pnl_absolute, 2)

    def _calculate_holding_days(self, opened_at: str, closed_at: str) -> int:
        """Calculate holding days between two timestamps.
        
        Args:
            opened_at: ISO format opening timestamp.
            closed_at: ISO format closing timestamp.
            
        Returns:
            Number of days held (as integer).
        """
        open_dt = datetime.fromisoformat(opened_at)
        close_dt = datetime.fromisoformat(closed_at)
        delta = close_dt - open_dt
        return delta.days

    def open_trade(
        self,
        ticker: str,
        action: str,
        entry_price: float,
        confidence: float,
        decision_data: dict
    ) -> str:
        """Open a new trade.
        
        Args:
            ticker: Stock/asset ticker symbol.
            action: BUY or SELL.
            entry_price: Entry price for the trade.
            confidence: Confidence level (0.0 to 1.0).
            decision_data: Additional decision metadata.
            
        Returns:
            The generated trade_id.
        """
        trade_id = self._generate_trade_id()
        now = datetime.now().isoformat()
        
        trade = Trade(
            trade_id=trade_id,
            ticker=ticker,
            date=now[:10],  # YYYY-MM-DD
            action=action.upper(),
            entry_price=entry_price,
            exit_price=None,
            exit_reason=None,
            pnl_percent=None,
            pnl_absolute=None,
            holding_days=None,
            confidence=confidence,
            decision_data=decision_data,
            status=TradeStatus.OPEN.value,
            opened_at=now,
            closed_at=None
        )
        
        self.trades.append(trade)
        self.save()
        return trade_id

    def close_trade(
        self,
        trade_id: str,
        exit_price: float,
        exit_reason: str
    ) -> dict | None:
        """Close an open trade.
        
        Args:
            trade_id: ID of the trade to close.
            exit_price: Exit price for the trade.
            exit_reason: Reason for exit (e.g., TAKE_PROFIT, STOP_LOSS).
            
        Returns:
            The closed trade as dict, or None if not found.
        """
        trade = next((t for t in self.trades if t.trade_id == trade_id), None)
        if not trade:
            return None
        
        if trade.status != TradeStatus.OPEN.value:
            return None
        
        now = datetime.now().isoformat()
        pnl_percent, pnl_absolute = self._calculate_pnl(
            trade.entry_price, exit_price, trade.action
        )
        holding_days = self._calculate_holding_days(trade.opened_at, now)
        
        trade.exit_price = exit_price
        trade.exit_reason = exit_reason
        trade.pnl_percent = pnl_percent
        trade.pnl_absolute = pnl_absolute
        trade.holding_days = holding_days
        trade.status = TradeStatus.CLOSED.value
        trade.closed_at = now
        
        self.save()
        return asdict(trade)

    def cancel_trade(self, trade_id: str) -> bool:
        """Cancel an open trade.
        
        Args:
            trade_id: ID of the trade to cancel.
            
        Returns:
            True if cancelled, False if not found or already closed.
        """
        trade = next((t for t in self.trades if t.trade_id == trade_id), None)
        if not trade or trade.status != TradeStatus.OPEN.value:
            return False
        
        now = datetime.now().isoformat()
        trade.status = TradeStatus.CANCELLED.value
        trade.closed_at = now
        self.save()
        return True

    def get_open_trades(self) -> list[dict]:
        """Get all currently open trades.
        
        Returns:
            List of open trades as dicts.
        """
        return [
            asdict(t) for t in self.trades
            if t.status == TradeStatus.OPEN.value
        ]

    def get_trade_history(
        self,
        status: str | None = None,
        ticker: str | None = None
    ) -> list[dict]:
        """Get trade history with optional filters.
        
        Args:
            status: Filter by status (OPEN, CLOSED, CANCELLED).
            ticker: Filter by ticker symbol.
            
        Returns:
            List of trades matching filters.
        """
        result = self.trades
        
        if status:
            result = [t for t in result if t.status == status]
        
        if ticker:
            result = [t for t in result if t.ticker.upper() == ticker.upper()]
        
        return [asdict(t) for t in result]

    def get_journal_stats(self) -> dict:
        """Get aggregated journal statistics.
        
        Returns:
            Dictionary with stats including total trades, win rate, etc.
        """
        closed_trades = [t for t in self.trades if t.status == TradeStatus.CLOSED.value]
        open_trades = [t for t in self.trades if t.status == TradeStatus.OPEN.value]
        cancelled_trades = [t for t in self.trades if t.status == TradeStatus.CANCELLED.value]
        
        total_closed = len(closed_trades)
        
        if total_closed == 0:
            return {
                "total_trades": len(self.trades),
                "open_trades": len(open_trades),
                "closed_trades": 0,
                "cancelled_trades": len(cancelled_trades),
                "win_rate": 0.0,
                "total_pnl_percent": 0.0,
                "total_pnl_absolute": 0.0,
                "avg_holding_days": 0.0,
                "best_trade": None,
                "worst_trade": None,
                "avg_confidence": 0.0,
            }
        
        winners = [t for t in closed_trades if t.pnl_percent and t.pnl_percent > 0]
        losers = [t for t in closed_trades if t.pnl_percent and t.pnl_percent <= 0]
        
        total_pnl_percent = sum(t.pnl_percent for t in closed_trades if t.pnl_percent)
        total_pnl_absolute = sum(t.pnl_absolute for t in closed_trades if t.pnl_absolute)
        avg_holding = sum(t.holding_days for t in closed_trades if t.holding_days) / total_closed
        avg_confidence = sum(t.confidence for t in closed_trades) / total_closed
        
        best = max(closed_trades, key=lambda t: t.pnl_percent) if closed_trades else None
        worst = min(closed_trades, key=lambda t: t.pnl_percent) if closed_trades else None
        
        return {
            "total_trades": len(self.trades),
            "open_trades": len(open_trades),
            "closed_trades": total_closed,
            "cancelled_trades": len(cancelled_trades),
            "win_rate": round(len(winners) / total_closed * 100, 2) if total_closed > 0 else 0.0,
            "total_pnl_percent": round(total_pnl_percent, 2),
            "total_pnl_absolute": round(total_pnl_absolute, 2),
            "avg_holding_days": round(avg_holding, 2),
            "best_trade": asdict(best) if best else None,
            "worst_trade": asdict(worst) if worst else None,
            "avg_confidence": round(avg_confidence, 2),
            "winners": len(winners),
            "losers": len(losers),
        }

    def save(self) -> None:
        """Save trades to JSON file."""
        data = [asdict(t) for t in self.trades]
        with open(self.filepath, 'w') as f:
            json.dump(data, f, indent=2)

    def load(self) -> None:
        """Load trades from JSON file."""
        if not self.filepath.exists():
            self.trades = []
            return
        
        try:
            with open(self.filepath, 'r') as f:
                data = json.load(f)
            self.trades = [Trade(**t) for t in data]
        except (json.JSONDecodeError, TypeError):
            self.trades = []
