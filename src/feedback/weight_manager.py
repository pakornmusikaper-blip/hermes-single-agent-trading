"""
Weight Manager - Manage and adjust persona weights for trading agent system.
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional

# Workspace path for storing weights
WORKSPACE_PATH = "/home/pakorn/Desktop/hermes-single-agent-trading/hermes-single-agent-trading"
WEIGHTS_FILE = os.path.join(WORKSPACE_PATH, "workspaces", "weights.json")

# Default personas and their initial weights
DEFAULT_PERSONAS = [
    "fundamentals_analyst",
    "sentiment_analyst",
    "news_analyst",
    "technical_analyst",
    "bullish_researcher",
    "bearish_researcher",
    "trader_agent",
    "risk_management",
    "portfolio_manager"
]

# Weight boundaries
MIN_WEIGHT = 0.3
MAX_WEIGHT = 2.0

# Adjustment values for outcome calibration
WIN_ADJUSTMENT = 0.05
LOSS_ADJUSTMENT = -0.10
CORRECTED_BIAS_ADJUSTMENT = 0.05
FALSE_NEGATIVE_ADJUSTMENT = -0.05


class WeightManager:
    """Manages persona weights with persistent storage."""

    def __init__(self, weights_file: Optional[str] = None):
        """Initialize the WeightManager.
        
        Args:
            weights_file: Optional custom path to weights JSON file.
        """
        self.weights_file = weights_file or WEIGHTS_FILE
        self._ensure_directories()
        self._ensure_weights_file()
        self._weights = self._load_weights()

    def _ensure_directories(self) -> None:
        """Create necessary directories if they don't exist."""
        os.makedirs(os.path.dirname(self.weights_file), exist_ok=True)

    def _ensure_weights_file(self) -> None:
        """Create weights file with defaults if it doesn't exist."""
        if not os.path.exists(self.weights_file):
            initial_weights = {persona: 1.0 for persona in DEFAULT_PERSONAS}
            initial_data = {
                "weights": initial_weights,
                "adjustment_history": []
            }
            with open(self.weights_file, 'w') as f:
                json.dump(initial_data, f, indent=2)

    def _load_weights(self) -> Dict[str, float]:
        """Load weights from the JSON file."""
        try:
            with open(self.weights_file, 'r') as f:
                data = json.load(f)
            return data.get("weights", {persona: 1.0 for persona in DEFAULT_PERSONAS})
        except (json.JSONDecodeError, FileNotFoundError):
            return {persona: 1.0 for persona in DEFAULT_PERSONAS}

    def _save_data(self, data: Dict) -> None:
        """Save the full data structure to the JSON file."""
        with open(self.weights_file, 'w') as f:
            json.dump(data, f, indent=2)

    def _load_data(self) -> Dict:
        """Load the full data structure from the JSON file."""
        try:
            with open(self.weights_file, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return {
                "weights": {persona: 1.0 for persona in DEFAULT_PERSONAS},
                "adjustment_history": []
            }

    def get_weights(self) -> Dict[str, float]:
        """Get all current weights.
        
        Returns:
            Dict mapping persona names to their current weights.
        """
        return self._weights.copy()

    def adjust_weight(self, persona: str, adjustment: float) -> float:
        """Adjust a persona's weight by a given amount.
        
        Args:
            persona: Name of the persona to adjust.
            adjustment: Float adjustment amount (e.g., +0.1 or -0.1).
            
        Returns:
            The new weight after adjustment.
            
        Raises:
            ValueError: If persona doesn't exist.
        """
        if persona not in self._weights:
            raise ValueError(f"Unknown persona: {persona}")

        new_weight = self._weights[persona] + adjustment
        # Cap weight at boundaries
        new_weight = max(MIN_WEIGHT, min(MAX_WEIGHT, new_weight))
        self._weights[persona] = new_weight

        # Persist to file
        data = self._load_data()
        data["weights"] = self._weights
        data["adjustment_history"].append({
            "persona": persona,
            "adjustment": adjustment,
            "reason": f"Manual adjustment: {adjustment:+}",
            "timestamp": datetime.now().isoformat()
        })
        self._save_data(data)

        return new_weight

    def calibrate_outcome(self, predicted_correct: bool, actual_outcome: bool) -> float:
        """Calculate the weight adjustment based on prediction outcome.
        
        Args:
            predicted_correct: Whether the prediction was correct (True/False).
            actual_outcome: Whether the actual outcome was positive (True/False).
            
        Returns:
            The calculated adjustment value.
        """
        if predicted_correct and actual_outcome:
            # WIN: prediction was correct and outcome was positive
            return WIN_ADJUSTMENT
        elif predicted_correct and not actual_outcome:
            # LOSS: prediction was correct but outcome was negative
            return LOSS_ADJUSTMENT
        elif not predicted_correct and actual_outcome:
            # Corrected bias: prediction was wrong but outcome was positive
            return CORRECTED_BIAS_ADJUSTMENT
        else:
            # Both wrong: prediction was wrong and outcome was negative
            return FALSE_NEGATIVE_ADJUSTMENT

    def apply_outcome(self, trade_result: Dict) -> Dict[str, float]:
        """Apply outcome-based adjustments to all relevant personas.
        
        Args:
            trade_result: Dict containing trade outcome information.
                Expected keys:
                    - predicted_correct (bool): Whether the prediction was correct.
                    - actual_outcome (bool): Whether the trade was successful.
                    - personas (list, optional): List of personas to adjust.
                      Defaults to all personas.
                      
        Returns:
            Dict mapping adjusted personas to their new weights.
        """
        predicted_correct = trade_result.get("predicted_correct", False)
        actual_outcome = trade_result.get("actual_outcome", False)
        personas = trade_result.get("personas", DEFAULT_PERSONAS)

        adjustment = self.calibrate_outcome(predicted_correct, actual_outcome)
        
        result = {}
        for persona in personas:
            if persona in self._weights:
                new_weight = self.adjust_weight(persona, adjustment)
                result[persona] = new_weight

        return result

    def reset_weights(self) -> Dict[str, float]:
        """Reset all weights to default 1.0.
        
        Returns:
            Dict of all personas with their reset weights (1.0).
        """
        self._weights = {persona: 1.0 for persona in DEFAULT_PERSONAS}
        
        data = self._load_data()
        data["weights"] = self._weights
        data["adjustment_history"].append({
            "persona": "all",
            "adjustment": 0.0,
            "reason": "Weight reset to default 1.0",
            "timestamp": datetime.now().isoformat()
        })
        self._save_data(data)

        return self._weights.copy()

    def get_weight_report(self) -> Dict:
        """Get a comprehensive report of weights and adjustment history.
        
        Returns:
            Dict containing:
                - weights: Current weights for all personas.
                - adjustment_history: List of all adjustments made.
        """
        data = self._load_data()
        return {
            "weights": self._weights.copy(),
            "adjustment_history": data.get("adjustment_history", [])
        }


if __name__ == "__main__":
    # Simple test when run directly
    w = WeightManager()
    print("Initial weights:", w.get_weights())
    w.adjust_weight("trader_agent", 0.1)
    print("After adjustment:", w.get_weights())
