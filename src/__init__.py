"""
Hermes Single-Agent Trading Framework
สร้างโดย: MiniMax Agent
เวอร์ชัน: 1.0.0
"""

__version__ = "1.0.0"
__author__ = "MiniMax Agent"

from .hermes_agent import HermesAgent
from .persona_manager import PersonaManager
from .persona_definitions import PERSONA_REGISTRY
from .trading_workflow import TradingWorkflow

__all__ = [
    "HermesAgent",
    "PersonaManager",
    "PERSONA_REGISTRY",
    "TradingWorkflow",
]
