"""
Sentiment Analysis Tools - เครื่องมือวิเคราะห์ Sentiment
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class SentimentTools:
    """
    เครื่องมือสำหรับวิเคราะห์ Sentiment จาก Social Media และข่าว
    """

    def __init__(self):
        """Initialize Sentiment Tools"""
        pass

    def calculate_sentiment_score(
        self,
        texts: List[str],
        weights: Optional[List[float]] = None
    ) -> Dict[str, Any]:
        """
        คำนวณ Sentiment Score จากข้อความหลายข้อความ

        Args:
            texts: List of text to analyze
            weights: Optional weights for each text

        Returns:
            Dict with sentiment analysis
        """
        if not texts:
            return {
                "score": 0.5,
                "label": "Neutral",
                "positive": 0,
                "negative": 0,
                "neutral": 0,
                "confidence": 0
            }

        # Simple sentiment keywords
        positive_words = [
            "bullish", "buy", "strong", "growth", "profit", "up", "high", "beat",
            "surge", "rally", "gain", "outperform", "upgrade", "optimistic", "moon",
            "to the moon", "hold", "long", "calls", "breakout", "momentum"
        ]

        negative_words = [
            "bearish", "sell", "weak", "loss", "down", "low", "miss", "crash",
            "drop", "decline", "underperform", "downgrade", "pessimistic", "put",
            "dump", "short", "breakdown", "warning", "risk", "concern"
        ]

        scores = []
        positive_count = 0
        negative_count = 0
        neutral_count = 0

        for text in texts:
            text_lower = text.lower()
            pos_count = sum(1 for word in positive_words if word in text_lower)
            neg_count = sum(1 for word in negative_words if word in text_lower)

            if pos_count > neg_count:
                score = min(0.5 + (pos_count - neg_count) * 0.1, 1.0)
                positive_count += 1
            elif neg_count > pos_count:
                score = max(0.5 - (neg_count - pos_count) * 0.1, 0.0)
                negative_count += 1
            else:
                score = 0.5
                neutral_count += 1

            scores.append(score)

        # Apply weights if provided
        if weights and len(weights) == len(scores):
            weighted_score = sum(s * w for s, w in zip(scores, weights))
            total_weight = sum(weights)
            avg_score = weighted_score / total_weight
        else:
            avg_score = sum(scores) / len(scores)

        # Determine label
        if avg_score > 0.65:
            label = "Very Bullish"
        elif avg_score > 0.55:
            label = "Bullish"
        elif avg_score > 0.45:
            label = "Neutral"
        elif avg_score > 0.35:
            label = "Bearish"
        else:
            label = "Very Bearish"

        return {
            "score": round(avg_score, 3),
            "label": label,
            "positive": positive_count,
            "negative": negative_count,
            "neutral": neutral_count,
            "total": len(texts),
            "confidence": round(min(len(texts) / 10, 0.9), 2)
        }

    def analyze_social_sentiment(
        self,
        ticker: str,
        platform: str = "all"
    ) -> Dict[str, Any]:
        """
        วิเคราะห์ Sentiment จาก Social Media

        Args:
            ticker: Ticker symbol
            platform: Platform filter ("twitter", "reddit", "stocktwits", "all")

        Returns:
            Dict with social sentiment analysis
        """
        # Mock social data
        mock_data = {
            "twitter": {
                "mentions": 8500,
                "sentiment_score": 0.72,
                "sentiment_label": "Bullish",
                "top_hashtags": ["#NVDA", "#AI", "#Tech", "#Stocks"],
                "engagement_rate": 4.5
            },
            "reddit": {
                "mentions": 4200,
                "sentiment_score": 0.68,
                "sentiment_label": "Bullish",
                "subreddits": ["r/wallstreetbets", "r/stocks", "r/investing"],
                "avg_score": 245
            },
            "stocktwits": {
                "mentions": 2800,
                "sentiment_score": 0.75,
                "sentiment_label": "Bullish",
                "bullish_percent": 72,
                "bearish_percent": 28
            }
        }

        if platform != "all":
            return {
                "ticker": ticker,
                "platform": platform,
                "data": mock_data.get(platform, {}),
                "timestamp": datetime.now().isoformat()
            }

        # Aggregate all platforms
        all_scores = []
        platform_breakdown = {}

        for plat, data in mock_data.items():
            all_scores.append(data["sentiment_score"])
            platform_breakdown[plat] = {
                "mentions": data["mentions"],
                "sentiment": data["sentiment_score"],
                "label": data["sentiment_label"]
            }

        avg_score = sum(all_scores) / len(all_scores)

        return {
            "ticker": ticker,
            "overall_sentiment": {
                "score": round(avg_score, 3),
                "label": "Bullish" if avg_score > 0.55 else "Bearish" if avg_score < 0.45 else "Neutral",
                "trend": "Improving" if avg_score > 0.5 else "Declining"
            },
            "platform_breakdown": platform_breakdown,
            "total_mentions": sum(d["mentions"] for d in mock_data.values()),
            "timestamp": datetime.now().isoformat()
        }

    def track_sentiment_trend(
        self,
        ticker: str,
        period: str = "7d"
    ) -> Dict[str, Any]:
        """
        ติดตามแนวโน้ม Sentiment ตามเวลา

        Args:
            ticker: Ticker symbol
            period: Time period ("24h", "7d", "30d", "90d")

        Returns:
            Dict with sentiment trend data
        """
        # Mock trend data
        period_days = {"24h": 1, "7d": 7, "30d": 30, "90d": 90}.get(period, 7)

        trend_data = []
        base_score = 0.60

        for i in range(period_days):
            date = datetime.now().date()
            score = base_score + (i * 0.01) + (i % 3) * 0.02
            trend_data.append({
                "date": (date - datetime.timedelta(days=period_days-i-1)).isoformat(),
                "score": round(min(score, 0.85), 3)
            })

        # Calculate trend direction
        if len(trend_data) >= 2:
            first_score = trend_data[0]["score"]
            last_score = trend_data[-1]["score"]
            change = last_score - first_score

            if change > 0.05:
                trend_direction = "Improving"
            elif change < -0.05:
                trend_direction = "Declining"
            else:
                trend_direction = "Stable"
        else:
            trend_direction = "Unknown"

        return {
            "ticker": ticker,
            "period": period,
            "trend_direction": trend_direction,
            "trend_data": trend_data,
            "start_score": trend_data[0]["score"] if trend_data else 0.5,
            "end_score": trend_data[-1]["score"] if trend_data else 0.5,
            "change": round(trend_data[-1]["score"] - trend_data[0]["score"], 3) if trend_data else 0
        }

    def identify_influencers(
        self,
        ticker: str,
        min_followers: int = 10000
    ) -> Dict[str, Any]:
        """
        ระบุ Influencers ที่มีผลต่อ Sentiment

        Args:
            ticker: Ticker symbol
            min_followers: Minimum follower count

        Returns:
            Dict with influencer analysis
        """
        # Mock influencer data
        influencers = [
            {
                "username": "@TechAnalyst",
                "platform": "Twitter",
                "followers": 250000,
                "sentiment": "Bullish",
                "recent_call": "NVDA to $1000",
                "accuracy": 0.78,
                "influence_score": 9.2
            },
            {
                "username": "@StockMarketGuru",
                "platform": "Twitter",
                "followers": 180000,
                "sentiment": "Neutral",
                "recent_call": "Hold NVDA",
                "accuracy": 0.72,
                "influence_score": 8.5
            },
            {
                "username": "u/ValueInvestor",
                "platform": "Reddit",
                "followers": 45000,
                "sentiment": "Bullish",
                "recent_call": "Long NVDA calls",
                "accuracy": 0.65,
                "influence_score": 7.2
            }
        ]

        # Filter by min followers and sort by influence
        filtered = sorted(
            [i for i in influencers if i["followers"] >= min_followers],
            key=lambda x: x["influence_score"],
            reverse=True
        )

        bullish_count = sum(1 for i in filtered if i["sentiment"] == "Bullish")
        bearish_count = sum(1 for i in filtered if i["sentiment"] == "Bearish")

        return {
            "ticker": ticker,
            "influencers": filtered,
            "summary": {
                "total": len(filtered),
                "bullish": bullish_count,
                "bearish": bearish_count,
                "neutral": len(filtered) - bullish_count - bearish_count
            },
            "timestamp": datetime.now().isoformat()
        }

    def detect_viral_sentiment(
        self,
        ticker: str
    ) -> Dict[str, Any]:
        """
        ตรวจจับ Viral Sentiment

        Args:
            ticker: Ticker symbol

        Returns:
            Dict with viral sentiment alerts
        """
        # Mock viral detection
        return {
            "ticker": ticker,
            "viral_detected": True,
            "alerts": [
                {
                    "type": "Spike in Mentions",
                    "severity": "High",
                    "description": "Mentions increased 300% in last hour",
                    "sentiment": "Bullish"
                },
                {
                    "type": "Celebrity Tweet",
                    "severity": "Medium",
                    "description": "Influencer mentioned ticker to 1M+ followers",
                    "sentiment": "Bullish"
                }
            ],
            "volume_spike": 3.5,
            "sentiment_spike": 0.15,
            "recommendation": "Monitor closely - potential price movement"
        }

    def generate_sentiment_report(
        self,
        ticker: str,
        texts: List[str] = None
    ) -> Dict[str, Any]:
        """
        สร้างรายงาน Sentiment แบบครบถ้วน

        Args:
            ticker: Ticker symbol
            texts: Optional list of texts to analyze

        Returns:
            Complete sentiment report
        """
        report = {
            "ticker": ticker,
            "generated_at": datetime.now().isoformat()
        }

        # Social sentiment
        report["social_sentiment"] = self.analyze_social_sentiment(ticker)

        # Trend analysis
        report["sentiment_trend"] = self.track_sentiment_trend(ticker)

        # Influencers
        report["influencers"] = self.identify_influencers(ticker)

        # Viral detection
        report["viral_alerts"] = self.detect_viral_sentiment(ticker)

        # Text sentiment if provided
        if texts:
            report["text_sentiment"] = self.calculate_sentiment_score(texts)

        # Overall sentiment
        social_score = report["social_sentiment"]["overall_sentiment"]["score"]
        trend_score = 0.5 + report["sentiment_trend"]["change"]

        if texts:
            text_score = report["text_sentiment"]["score"]
            overall_score = (social_score + trend_score + text_score) / 3
        else:
            overall_score = (social_score + trend_score) / 2

        report["overall"] = {
            "score": round(overall_score, 3),
            "label": "Bullish" if overall_score > 0.55 else "Bearish" if overall_score < 0.45 else "Neutral",
            "confidence": 0.75
        }

        return report
