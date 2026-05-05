"""
Test Suite for Hermes Single-Agent Trading Framework
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import pytest
import asyncio
from src.hermes_agent import HermesAgent
from src.persona_manager import PersonaManager
from src.trading_workflow import TradingWorkflow
from src.persona_definitions import PERSONA_DEFINITIONS, PERSONA_REGISTRY, WORKFLOW_ORDER
from src.tools.technical_analysis import TechnicalAnalysisTools
from src.tools.sentiment import SentimentTools


class TestHermesAgent:
    """Test Hermes Agent"""

    def test_initialization(self):
        """Test agent initialization"""
        agent = HermesAgent()
        assert agent is not None
        assert agent.mock_mode is True  # No API key

    def test_set_persona(self):
        """Test setting persona"""
        agent = HermesAgent()
        persona = PERSONA_DEFINITIONS["fundamentals_analyst"]
        agent.set_persona(persona)
        assert agent.current_persona == persona

    def test_get_state(self):
        """Test getting agent state"""
        agent = HermesAgent()
        state = agent.get_current_state()
        assert "agent_id" in state
        assert "session_id" in state


class TestPersonaManager:
    """Test Persona Manager"""

    def test_initialization(self):
        """Test manager initialization"""
        manager = PersonaManager()
        assert len(manager.personas) == 10

    def test_get_persona(self):
        """Test getting persona"""
        manager = PersonaManager()
        persona = manager.get_persona("fundamentals_analyst")
        assert persona is not None
        assert persona["name"] == "Fundamentals Analyst"

    def test_get_workspace(self):
        """Test getting workspace path"""
        manager = PersonaManager()
        workspace = manager.get_workspace("fundamentals_analyst")
        assert workspace.name == "fundamentals"

    def test_workflow_order(self):
        """Test workflow order"""
        manager = PersonaManager()
        order = manager.get_workflow_order()
        assert len(WORKFLOW_ORDER) == 10
        assert order[0].value == "fundamentals_analyst"
        assert order[-1].value == "calibration_tracker"


class TestTradingWorkflow:
    """Test Trading Workflow"""

    def test_initialization(self):
        """Test workflow initialization"""
        agent = HermesAgent()
        manager = PersonaManager()
        workflow = TradingWorkflow(agent, manager)
        assert workflow is not None

    @pytest.mark.asyncio
    async def test_run_workflow(self):
        """Test running full workflow"""
        agent = HermesAgent()
        manager = PersonaManager()
        workflow = TradingWorkflow(agent, manager)

        result = await workflow.analyze_and_trade(
            ticker="TEST",
            date="2026-01-15",
            depth=1
        )

        assert result is not None
        assert "status" in result


class TestPersonaDefinitions:
    """Test Persona Definitions"""

    def test_all_personas_defined(self):
        """Test all 10 personas are defined"""
        assert len(PERSONA_DEFINITIONS) == 10

    def test_persona_registry(self):
        """Test persona registry"""
        assert len(PERSONA_REGISTRY) == 10
        assert "fundamentals_analyst" in PERSONA_REGISTRY
        assert "portfolio_manager" in PERSONA_REGISTRY

    def test_workflow_order_length(self):
        """Test workflow has 10 steps"""
        assert len(WORKFLOW_ORDER) == 10

    def test_persona_icons(self):
        """Test all personas have icons"""
        for key, persona in PERSONA_DEFINITIONS.items():
            assert "icon" in persona
            assert "color" in persona


class TestTechnicalAnalysis:
    """Test Technical Analysis Tools"""

    def test_rsi_calculation(self):
        """Test RSI calculation"""
        tools = TechnicalAnalysisTools()
        prices = [100 + i for i in range(20)]
        result = tools.calculate_rsi(prices)
        assert "rsi" in result
        assert "signal" in result

    def test_macd_calculation(self):
        """Test MACD calculation"""
        tools = TechnicalAnalysisTools()
        prices = [100 + i for i in range(30)]
        result = tools.calculate_macd(prices)
        assert "macd" in result
        assert "signal" in result

    def test_bollinger_bands(self):
        """Test Bollinger Bands calculation"""
        tools = TechnicalAnalysisTools()
        prices = [100 + (i % 5) for i in range(25)]
        result = tools.calculate_bollinger_bands(prices)
        assert "upper" in result
        assert "middle" in result
        assert "lower" in result


class TestSentimentAnalysis:
    """Test Sentiment Analysis Tools"""

    def test_sentiment_score(self):
        """Test sentiment score calculation"""
        tools = SentimentTools()
        texts = [
            "NVDA is showing strong bullish momentum",
            "Great earnings report, buying more",
            "Concerned about competition"
        ]
        result = tools.calculate_sentiment_score(texts)
        assert "score" in result
        assert "label" in result

    def test_social_sentiment(self):
        """Test social sentiment analysis"""
        tools = SentimentTools()
        result = tools.analyze_social_sentiment("NVDA")
        assert "overall_sentiment" in result


def run_tests():
    """Run all tests"""
    pytest.main([__file__, "-v"])


if __name__ == "__main__":
    run_tests()
