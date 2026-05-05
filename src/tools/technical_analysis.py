"""
Technical Analysis Tools - เครื่องมือวิเคราะห์ทางเทคนิค
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class TechnicalAnalysisTools:
    """
    เครื่องมือสำหรับวิเคราะห์ทางเทคนิค
    """

    def __init__(self):
        """Initialize Technical Analysis Tools"""
        pass

    def calculate_rsi(
        self,
        prices: List[float],
        period: int = 14
    ) -> Dict[str, Any]:
        """
        คำนวณ RSI (Relative Strength Index)

        Args:
            prices: List of closing prices
            period: RSI period (default 14)

        Returns:
            Dict with RSI value and signal
        """
        if len(prices) < period:
            return {"rsi": 50, "signal": "Neutral", "interpretation": "Insufficient data"}

        # Calculate price changes
        changes = [prices[i] - prices[i-1] for i in range(1, len(prices))]

        # Separate gains and losses
        gains = [c if c > 0 else 0 for c in changes]
        losses = [-c if c < 0 else 0 for c in changes]

        # Calculate average gains and losses
        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period

        # Calculate RS and RSI
        rs = avg_gain / avg_loss if avg_loss > 0 else 0
        rsi = 100 - (100 / (1 + rs))

        # Determine signal
        if rsi > 70:
            signal = "Overbought"
            interpretation = "RSI above 70 - potential pullback"
        elif rsi < 30:
            signal = "Oversold"
            interpretation = "RSI below 30 - potential bounce"
        elif rsi > 50:
            signal = "Bullish"
            interpretation = "RSI above 50 - positive momentum"
        else:
            signal = "Bearish"
            interpretation = "RSI below 50 - negative momentum"

        return {
            "rsi": round(rsi, 2),
            "signal": signal,
            "interpretation": interpretation,
            "period": period
        }

    def calculate_macd(
        self,
        prices: List[float],
        fast: int = 12,
        slow: int = 26,
        signal: int = 9
    ) -> Dict[str, Any]:
        """
        คำนวณ MACD (Moving Average Convergence Divergence)

        Args:
            prices: List of closing prices
            fast: Fast EMA period
            slow: Slow EMA period
            signal: Signal line period

        Returns:
            Dict with MACD values and signal
        """
        if len(prices) < slow:
            return {"macd": 0, "signal_line": 0, "histogram": 0, "signal": "Neutral"}

        # Calculate EMAs
        def ema(data, period):
            multiplier = 2 / (period + 1)
            ema_values = [data[0]]
            for price in data[1:]:
                ema_values.append((price - ema_values[-1]) * multiplier + ema_values[-1])
            return ema_values

        ema_fast = ema(prices, fast)
        ema_slow = ema(prices, slow)

        # Calculate MACD line
        macd_line = [ema_fast[i] - ema_slow[i] for i in range(len(prices))]

        # Calculate signal line
        signal_line = ema(macd_line, signal)

        # Current values
        current_macd = macd_line[-1]
        current_signal = signal_line[-1]
        histogram = current_macd - current_signal

        # Determine signal
        if histogram > 0 and histogram > histogram * 0.1:
            signal = "Bullish"
        elif histogram < 0 and histogram < -histogram * 0.1:
            signal = "Bearish"
        else:
            signal = "Neutral"

        return {
            "macd": round(current_macd, 2),
            "signal_line": round(current_signal, 2),
            "histogram": round(histogram, 2),
            "signal": signal,
            "crossover": "Bullish" if histogram > 0 and macd_line[-2] < signal_line[-2] else "Bearish" if histogram < 0 and macd_line[-2] > signal_line[-2] else "None"
        }

    def calculate_moving_averages(
        self,
        prices: List[float],
        periods: List[int] = [20, 50, 200]
    ) -> Dict[str, Any]:
        """
        คำนวณ Moving Averages

        Args:
            prices: List of closing prices
            periods: List of MA periods

        Returns:
            Dict with MA values and signals
        """
        result = {}

        for period in periods:
            if len(prices) < period:
                result[f"sma_{period}"] = {"value": None, "signal": "Insufficient data"}
                continue

            # Calculate SMA
            sma = sum(prices[-period:]) / period
            current_price = prices[-1]

            # Calculate EMA
            multiplier = 2 / (period + 1)
            ema_values = [prices[0]]
            for price in prices[1:]:
                ema_values.append((price - ema_values[-1]) * multiplier + ema_values[-1])
            ema = ema_values[-1]

            # Signal based on price vs MA
            if current_price > sma:
                signal = "Bullish"
                position = "Above"
            else:
                signal = "Bearish"
                position = "Below"

            result[f"sma_{period}"] = {
                "value": round(sma, 2),
                "ema": round(ema, 2),
                "position": position,
                "signal": signal,
                "distance_percent": round((current_price - sma) / sma * 100, 2)
            }

        return result

    def calculate_bollinger_bands(
        self,
        prices: List[float],
        period: int = 20,
        std_dev: float = 2.0
    ) -> Dict[str, Any]:
        """
        คำนวณ Bollinger Bands

        Args:
            prices: List of closing prices
            period: Period for calculation
            std_dev: Standard deviations for bands

        Returns:
            Dict with Bollinger Band values
        """
        if len(prices) < period:
            return {"upper": None, "middle": None, "lower": None, "signal": "Insufficient data"}

        # Calculate middle band (SMA)
        middle = sum(prices[-period:]) / period

        # Calculate standard deviation
        variance = sum((p - middle) ** 2 for p in prices[-period:]) / period
        std = variance ** 0.5

        # Calculate bands
        upper = middle + (std_dev * std)
        lower = middle - (std_dev * std)

        current_price = prices[-1]

        # Determine position and signal
        if current_price > upper:
            position = "Above Upper Band"
            signal = "Overbought"
        elif current_price < lower:
            position = "Below Lower Band"
            signal = "Oversold"
        elif current_price > middle:
            position = "Above Middle"
            signal = "Bullish"
        else:
            position = "Below Middle"
            signal = "Bearish"

        return {
            "upper": round(upper, 2),
            "middle": round(middle, 2),
            "lower": round(lower, 2),
            "current_price": current_price,
            "position": position,
            "signal": signal,
            "bandwidth": round((upper - lower) / middle * 100, 2),
            "period": period,
            "std_dev": std_dev
        }

    def find_support_resistance(
        self,
        prices: List[float],
        high_prices: List[float],
        low_prices: List[float],
        lookback: int = 20
    ) -> Dict[str, Any]:
        """
        หา Support และ Resistance Levels

        Args:
            prices: List of closing prices
            high_prices: List of high prices
            low_prices: List of low prices
            lookback: Number of periods to look back

        Returns:
            Dict with support and resistance levels
        """
        if len(prices) < lookback:
            return {"support": [], "resistance": [], "signal": "Insufficient data"}

        # Find local highs and lows
        highs = []
        lows = []

        for i in range(2, len(high_prices) - 2):
            # Resistance (local high)
            if high_prices[i] > high_prices[i-1] and high_prices[i] > high_prices[i-2]:
                if high_prices[i] > high_prices[i+1] and high_prices[i] > high_prices[i+2]:
                    highs.append(high_prices[i])

            # Support (local low)
            if low_prices[i] < low_prices[i-1] and low_prices[i] < low_prices[i-2]:
                if low_prices[i] < low_prices[i+1] and low_prices[i] < low_prices[i+2]:
                    lows.append(low_prices[i])

        # Cluster similar levels
        def cluster_levels(levels: List[float], threshold: float = 0.02) -> List[float]:
            if not levels:
                return []
            sorted_levels = sorted(levels)
            clusters = [[sorted_levels[0]]]

            for level in sorted_levels[1:]:
                if level <= clusters[-1][-1] * (1 + threshold):
                    clusters[-1].append(level)
                else:
                    clusters.append([level])

            return [sum(c) / len(c) for c in clusters]

        resistance = cluster_levels(highs)[-3:]  # Top 3
        support = cluster_levels(lows)[:3]  # Bottom 3

        current_price = prices[-1]

        # Determine nearest levels
        nearest_support = max([s for s in support if s < current_price], default=current_price * 0.95)
        nearest_resistance = min([r for r in resistance if r > current_price], default=current_price * 1.05)

        return {
            "support": [round(s, 2) for s in support],
            "resistance": [round(r, 2) for r in resistance],
            "nearest_support": round(nearest_support, 2),
            "nearest_resistance": round(nearest_resistance, 2),
            "distance_to_support": round((current_price - nearest_support) / current_price * 100, 2),
            "distance_to_resistance": round((nearest_resistance - current_price) / current_price * 100, 2),
            "signal": "Bullish" if current_price > nearest_resistance * 0.98 else "Bearish" if current_price < nearest_support * 1.02 else "Neutral"
        }

    def calculate_volume_profile(
        self,
        prices: List[float],
        volumes: List[int],
        bins: int = 20
    ) -> Dict[str, Any]:
        """
        คำนวณ Volume Profile

        Args:
            prices: List of closing prices
            volumes: List of volumes
            bins: Number of price bins

        Returns:
            Dict with volume profile analysis
        """
        if len(prices) != len(volumes) or len(prices) < bins:
            return {"poc": None, "value_area": None, "signal": "Insufficient data"}

        # Create price bins
        min_price = min(prices)
        max_price = max(prices)
        bin_size = (max_price - min_price) / bins

        # Calculate volume per price bin
        volume_bins = {}
        for price, vol in zip(prices, volumes):
            bin_idx = int((price - min_price) / bin_size)
            bin_idx = min(bin_idx, bins - 1)
            price_level = min_price + (bin_idx + 0.5) * bin_size

            if price_level not in volume_bins:
                volume_bins[price_level] = 0
            volume_bins[price_level] += vol

        # Find Point of Control (POC)
        poc = max(volume_bins.keys(), key=lambda x: volume_bins[x])

        # Calculate Value Area (70% of volume)
        sorted_bins = sorted(volume_bins.items(), key=lambda x: x[1], reverse=True)
        total_volume = sum(volume_bins.values())
        value_area_threshold = total_volume * 0.70

        value_area = []
        cum_volume = 0
        for level, vol in sorted_bins:
            value_area.append(level)
            cum_volume += vol
            if cum_volume >= value_area_threshold:
                break

        value_area = [min(value_area), max(value_area)]

        current_price = prices[-1]
        if current_price > value_area[1]:
            signal = "Above Value Area"
        elif current_price < value_area[0]:
            signal = "Below Value Area"
        else:
            signal = "Inside Value Area"

        return {
            "poc": round(poc, 2),
            "value_area": [round(v, 2) for v in value_area],
            "current_price": current_price,
            "signal": signal
        }

    def generate_technical_summary(
        self,
        prices: List[float],
        high_prices: List[float],
        low_prices: List[float],
        volumes: List[int]
    ) -> Dict[str, Any]:
        """
        สร้างสรุปการวิเคราะห์ทางเทคนิค

        Args:
            prices: List of closing prices
            high_prices: List of high prices
            low_prices: List of low prices
            volumes: List of volumes

        Returns:
            Complete technical analysis summary
        """
        summary = {
            "rsi": self.calculate_rsi(prices),
            "macd": self.calculate_macd(prices),
            "moving_averages": self.calculate_moving_averages(prices),
            "bollinger_bands": self.calculate_bollinger_bands(prices),
            "support_resistance": self.find_support_resistance(prices, high_prices, low_prices),
            "volume_profile": self.calculate_volume_profile(prices, volumes),
            "current_price": prices[-1] if prices else None,
            "timestamp": datetime.now().isoformat()
        }

        # Calculate overall signal
        bullish_signals = 0
        bearish_signals = 0

        if summary["rsi"]["signal"] in ["Bullish", "Oversold"]:
            bullish_signals += 1
        elif summary["rsi"]["signal"] == "Bearish":
            bearish_signals += 1

        if summary["macd"]["signal"] == "Bullish":
            bullish_signals += 1
        elif summary["macd"]["signal"] == "Bearish":
            bearish_signals += 1

        for ma_key, ma_data in summary["moving_averages"].items():
            if ma_data.get("signal") == "Bullish":
                bullish_signals += 1
            elif ma_data.get("signal") == "Bearish":
                bearish_signals += 1

        if bullish_signals > bearish_signals:
            overall = "Bullish"
        elif bearish_signals > bullish_signals:
            overall = "Bearish"
        else:
            overall = "Neutral"

        summary["overall_signal"] = {
            "trend": overall,
            "bullish_signals": bullish_signals,
            "bearish_signals": bearish_signals,
            "neutral_signals": max(0, 7 - bullish_signals - bearish_signals)
        }

        return summary
