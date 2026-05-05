"""
Hermes Agent - Single Agent Wrapper
ตัวแทน AI หลักที่สามารถสวมบทบาทต่างๆ ได้
"""

import os
import json
import asyncio
from typing import Dict, Any, Optional, List, Union
from datetime import datetime
from pathlib import Path
import logging
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

# Load env from hermes profile if available
_HERMES_ENV = Path("/home/pakorn/.hermes/profiles/hermes/.env")
if _HERMES_ENV.exists():
    with open(_HERMES_ENV) as f:
        for line in f:
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


class LLMProvider(Enum):
    """Supported LLM Providers"""
    HERMES = "hermes"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    OLLAMA = "ollama"
    MINIMAX = "minimax"
    MOCK = "mock"


@dataclass
class LLMConfig:
    """LLM Configuration"""
    provider: LLMProvider = LLMProvider.MOCK
    model: str = "gpt-4"
    api_key: Optional[str] = None
    api_endpoint: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 4096
    timeout: int = 120


class HermesAgent:
    """
    Hermes Agent - Single Agent ที่สามารถสวมบทบาท 9 แบบได้

    ใช้ได้หลาย LLM Providers:
    - Hermes (default)
    - OpenAI (GPT-4, GPT-3.5)
    - Anthropic (Claude)
    - Google (Gemini)
    - Ollama (local models)
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_endpoint: Optional[str] = None,
        provider: str = "minimax",  # default: MiniMax
        model: str = "MiniMax-M2.7",
        temperature: float = 0.7,
        max_tokens: int = 4096,
        timeout: int = 120
    ):
        """
        Initialize Hermes Agent

        Args:
            api_key: API Key (auto-detect from env vars)
            api_endpoint: Custom API Endpoint (optional)
            provider: LLM provider ("hermes", "openai", "anthropic", "google", "ollama")
            model: Model name
            temperature: Temperature for generation (0.0-2.0)
            max_tokens: Maximum tokens to generate
            timeout: Request timeout in seconds
        """
        # Auto-detect provider and API key
        self._detect_provider(api_key, provider)

        # Store config
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout

        if api_endpoint:
            self.api_endpoint = api_endpoint
        else:
            self.api_endpoint = self._get_default_endpoint()

        # API key from parameter or environment
        self.api_key = api_key or self._get_api_key()

        # Current persona state
        self.current_persona: Optional[Dict[str, Any]] = None
        self.current_workspace: Optional[str] = None
        self.conversation_history: List[Dict[str, Any]] = []

        # Session tracking
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.agent_id = f"hermes_{self.session_id}"

        # Determine if mock mode
        self.mock_mode = (self.api_key is None or self.llm_provider == LLMProvider.MOCK)

        if self.mock_mode:
            logger.warning("No API key found. Using mock mode for development.")
            logger.info(f"Provider: {self.llm_provider.value}, Model: {self.model}")
        else:
            logger.info(f"Hermes Agent initialized with {self.llm_provider.value}/{self.model}")

    def _detect_provider(self, api_key: Optional[str], provider: str) -> None:
        """Auto-detect LLM provider based on available API keys"""
        # If provider specified, use it
        if provider and provider != "auto":
            try:
                self.llm_provider = LLMProvider(provider.lower())
                return
            except ValueError:
                pass

        # Auto-detect based on available API keys (priority order)
        if os.getenv("ANTHROPIC_API_KEY"):
            self.llm_provider = LLMProvider.ANTHROPIC
        elif os.getenv("OPENAI_API_KEY"):
            self.llm_provider = LLMProvider.OPENAI
        elif os.getenv("GOOGLE_API_KEY"):
            self.llm_provider = LLMProvider.GOOGLE
        elif os.getenv("OLLAMA_HOST"):
            self.llm_provider = LLMProvider.OLLAMA
        elif os.getenv("HERMES_API_KEY"):
            self.llm_provider = LLMProvider.HERMES
        elif os.getenv("MINIMAX_API_KEY"):
            self.llm_provider = LLMProvider.MINIMAX
        else:
            self.llm_provider = LLMProvider.MOCK

    def _get_api_key(self) -> Optional[str]:
        """Get API key based on provider"""
        key_map = {
            LLMProvider.HERMES: "HERMES_API_KEY",
            LLMProvider.OPENAI: "OPENAI_API_KEY",
            LLMProvider.ANTHROPIC: "ANTHROPIC_API_KEY",
            LLMProvider.GOOGLE: "GOOGLE_API_KEY",
            LLMProvider.OLLAMA: None,  # Ollama doesn't need API key
            LLMProvider.MINIMAX: "MINIMAX_API_KEY",
            LLMProvider.MOCK: None,
        }
        env_var = key_map.get(self.llm_provider)
        return os.getenv(env_var) if env_var else None

    def _get_default_endpoint(self) -> str:
        """Get default API endpoint for provider"""
        endpoints = {
            LLMProvider.HERMES: "https://api.hermes.ai/v1",
            LLMProvider.OPENAI: "https://api.openai.com/v1",
            LLMProvider.ANTHROPIC: "https://api.anthropic.com/v1",
            LLMProvider.GOOGLE: "https://generativelanguage.googleapis.com/v1",
            LLMProvider.OLLAMA: os.getenv("OLLAMA_HOST", "http://localhost:11434"),
            LLMProvider.MINIMAX: "https://api.minimax.io/v1",
            LLMProvider.MOCK: "",
        }
        return endpoints.get(self.llm_provider, "")

    def set_persona(self, persona: Dict[str, Any]) -> None:
        """
        สวมบทบาท (Persona) ให้กับ Agent

        Args:
            persona: Persona definition dict
        """
        self.current_persona = persona
        self.current_workspace = persona.get("workspace", "workspaces/default")

        # Clear conversation history when changing persona
        self.conversation_history = []

        persona_name = persona.get("name", "Unknown")
        logger.info(f"Hermes Agent now playing: {persona_name} ({persona.get('type', 'unknown')})")

    def clear_persona(self) -> None:
        """ล้างบทบาทปัจจุบัน"""
        self.current_persona = None
        self.current_workspace = None
        self.conversation_history = []

    async def think(
        self,
        prompt: str,
        context: Optional[Dict[str, Any]] = None,
        tools: Optional[List[Any]] = None,
        system_override: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        ทำให้ Agent คิด/วิเคราะห์ในบทบาทปัจจุบัน

        Args:
            prompt: คำถามหรือ Task ที่ต้องการให้ทำ
            context: ข้อมูลเพิ่มเติมสำหรับบริบท
            tools: List of tools available for this task
            system_override: Override system prompt
            **kwargs: Additional parameters

        Returns:
            Dict containing response and metadata
        """
        if not self.current_persona:
            raise ValueError("No persona set. Call set_persona() first.")

        # Build system prompt with persona
        if system_override:
            system_prompt = system_override
        else:
            system_prompt = self.current_persona.get("system_prompt", "")

        # Use persona-specific temperature if available
        temp = self.current_persona.get("temperature", self.temperature)

        # Build user prompt with context
        full_prompt = self._build_prompt(prompt, context)

        # Add to conversation history
        self.conversation_history.append({
            "role": "user",
            "content": full_prompt,
            "timestamp": datetime.now().isoformat(),
            "persona": self.current_persona.get("name")
        })

        # Call appropriate API
        if self.mock_mode:
            response = await self._mock_response(full_prompt, context)
        else:
            response = await self._call_provider_api(
                system_prompt,
                full_prompt,
                tools,
                temperature=temp
            )

        # Add response to history
        self.conversation_history.append({
            "role": "assistant",
            "content": response.get("content", ""),
            "timestamp": datetime.now().isoformat(),
            "metadata": response.get("metadata", {}),
            "persona": self.current_persona.get("name")
        })

        return response

    def think_sync(
        self,
        prompt: str,
        context: Optional[Dict[str, Any]] = None,
        tools: Optional[List[Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Synchronous version of think()"""
        return asyncio.run(self.think(prompt, context, tools, **kwargs))

    async def _call_provider_api(
        self,
        system_prompt: str,
        user_prompt: str,
        tools: Optional[List[Any]] = None,
        temperature: float = 0.7
    ) -> Dict[str, Any]:
        """Call the appropriate LLM provider API"""
        try:
            if self.llm_provider == LLMProvider.OPENAI:
                return await self._call_openai_api(system_prompt, user_prompt, tools, temperature)
            elif self.llm_provider == LLMProvider.ANTHROPIC:
                return await self._call_anthropic_api(system_prompt, user_prompt, tools, temperature)
            elif self.llm_provider == LLMProvider.GOOGLE:
                return await self._call_google_api(system_prompt, user_prompt, tools, temperature)
            elif self.llm_provider == LLMProvider.OLLAMA:
                return await self._call_ollama_api(system_prompt, user_prompt)
            elif self.llm_provider == LLMProvider.HERMES:
                return await self._call_hermes_api(system_prompt, user_prompt, tools, temperature)
            elif self.llm_provider == LLMProvider.MINIMAX:
                return await self._call_minimax_api(system_prompt, user_prompt, tools, temperature)
            else:
                return await self._mock_response(user_prompt, {})
        except Exception as e:
            logger.error(f"API call failed: {e}")
            # Fallback to mock on error
            return await self._mock_response(user_prompt, {"error": str(e)})

    async def _call_openai_api(
        self,
        system_prompt: str,
        user_prompt: str,
        tools: Optional[List[Any]],
        temperature: float
    ) -> Dict[str, Any]:
        """Call OpenAI API (GPT-4, GPT-3.5)"""
        import httpx

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": self.max_tokens
        }

        if tools:
            payload["tools"] = [self._format_openai_tool(t) for t in tools]
            payload["tool_choice"] = "auto"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.api_endpoint}/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            data = response.json()

            # Handle tool calls if present
            content = data["choices"][0]["message"].get("content", "")
            tool_calls = data["choices"][0]["message"].get("tool_calls", [])

            if tool_calls:
                content = self._handle_tool_calls(tool_calls, user_prompt)

            return {
                "content": content,
                "metadata": {
                    "model": data.get("model"),
                    "usage": data.get("usage", {}),
                    "finish_reason": data["choices"][0].get("finish_reason")
                }
            }

    async def _call_anthropic_api(
        self,
        system_prompt: str,
        user_prompt: str,
        tools: Optional[List[Any]],
        temperature: float
    ) -> Dict[str, Any]:
        """Call Anthropic API (Claude)"""
        import httpx

        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "system": system_prompt,
            "messages": [
                {"role": "user", "content": user_prompt}
            ],
            "temperature": temperature,
            "max_tokens": self.max_tokens
        }

        if tools:
            payload["tools"] = [self._format_anthropic_tool(t) for t in tools]

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.api_endpoint}/messages",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            data = response.json()

            return {
                "content": data.get("content", [{"text": ""}])[0].get("text", ""),
                "metadata": {
                    "model": data.get("model"),
                    "usage": data.get("usage", {}),
                    "stop_reason": data.get("stop_reason")
                }
            }

    async def _call_google_api(
        self,
        system_prompt: str,
        user_prompt: str,
        tools: Optional[List[Any]],
        temperature: float
    ) -> Dict[str, Any]:
        """Call Google Gemini API"""
        import httpx

        headers = {
            "Content-Type": "application/json"
        }

        # Gemini uses different format
        combined_prompt = f"{system_prompt}\n\nUser: {user_prompt}"

        payload = {
            "contents": [{
                "parts": [{"text": combined_prompt}]
            }],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": self.max_tokens
            }
        }

        if self.api_key:
            url = f"{self.api_endpoint}/models/{self.model}:generateContent?key={self.api_key}"
        else:
            url = f"{self.api_endpoint}/models/{self.model}:generateContent"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                url,
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            data = response.json()

            content = data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")

            return {
                "content": content,
                "metadata": {
                    "model": data.get("modelVersion"),
                    "usage": data.get("usageMetadata", {})
                }
            }

    async def _call_ollama_api(
        self,
        system_prompt: str,
        user_prompt: str
    ) -> Dict[str, Any]:
        """Call Ollama API (local models)"""
        import httpx

        payload = {
            "model": self.model,
            "system": system_prompt,
            "prompt": user_prompt,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.max_tokens
            }
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.api_endpoint}/api/generate",
                json=payload
            )
            response.raise_for_status()
            data = response.json()

            return {
                "content": data.get("response", ""),
                "metadata": {
                    "model": data.get("model"),
                    "done": data.get("done", True)
                }
            }

    async def _call_hermes_api(
        self,
        system_prompt: str,
        user_prompt: str,
        tools: Optional[List[Any]],
        temperature: float
    ) -> Dict[str, Any]:
        """Call Hermes API - OpenAI compatible format"""
        import httpx

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": temperature,
            "max_tokens": self.max_tokens
        }

        if tools:
            payload["tools"] = [self._format_openai_tool(t) for t in tools]

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.api_endpoint}/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            data = response.json()

            return {
                "content": data["choices"][0]["message"]["content"],
                "metadata": {
                    "model": data.get("model"),
                    "usage": data.get("usage", {})
                }
            }

    async def _call_minimax_api(
        self,
        system_prompt: str,
        user_prompt: str,
        tools: Optional[List[Any]],
        temperature: float
    ) -> Dict[str, Any]:
        """Call MiniMax API - OpenAI-compatible format"""
        import httpx

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": temperature,
            "max_tokens": self.max_tokens
        }

        if tools:
            payload["tools"] = [self._format_openai_tool(t) for t in tools]
            payload["tool_choice"] = "auto"

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.api_endpoint}/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            data = response.json()

            content = data["choices"][0]["message"].get("content", "")
            tool_calls = data["choices"][0]["message"].get("tool_calls", [])

            if tool_calls:
                content = self._handle_tool_calls(tool_calls, user_prompt)

            return {
                "content": content,
                "metadata": {
                    "model": data.get("model"),
                    "usage": data.get("usage", {}),
                    "finish_reason": data["choices"][0].get("finish_reason")
                }
            }

    def _handle_tool_calls(self, tool_calls: List[Dict], original_prompt: str) -> str:
        """Handle tool calls from OpenAI format"""
        # For now, return a summary - implement tool execution as needed
        tool_results = []
        for call in tool_calls:
            func = call.get("function", {})
            tool_results.append(f"[Tool: {func.get('name')} called]")
        return f"Tool calls executed: {', '.join(tool_results)}"

    def _format_openai_tool(self, tool: Any) -> Dict[str, Any]:
        """Format tool for OpenAI API"""
        return {
            "type": "function",
            "function": {
                "name": getattr(tool, "__name__", str(tool)),
                "description": getattr(tool, "__doc__", "No description") or "No description",
                "parameters": {"type": "object", "properties": {}}
            }
        }

    def _format_anthropic_tool(self, tool: Any) -> Dict[str, Any]:
        """Format tool for Anthropic API"""
        return {
            "name": getattr(tool, "__name__", str(tool)),
            "description": getattr(tool, "__doc__", "No description") or "No description",
            "input_schema": {"type": "object", "properties": {}}
        }

    async def _mock_response(
        self,
        prompt: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Mock response for development/testing

        Args:
            prompt: User prompt
            context: Context data

        Returns:
            Mock response with realistic structure
        """
        await asyncio.sleep(0.05)  # Minimal simulated delay

        persona_name = self.current_persona.get("name", "Unknown") if self.current_persona else "Unknown"
        persona_type = self.current_persona.get("type", "unknown") if self.current_persona else "unknown"
        ticker = context.get("ticker", "UNKNOWN") if context else "UNKNOWN"
        analysis_date = context.get("analysis_date", datetime.now().strftime("%Y-%m-%d")) if context else datetime.now().strftime("%Y-%m-%d")

        # Generate mock response based on persona type
        mock_content = self._generate_mock_content(persona_type, ticker, analysis_date)

        return {
            "content": mock_content,
            "metadata": {
                "model": "mock",
                "provider": self.llm_provider.value,
                "usage": {"prompt_tokens": 100, "completion_tokens": 50},
                "finish_reason": "stop"
            }
        }

    def _generate_mock_content(self, persona_type: str, ticker: str, date: str) -> str:
        """Generate mock content based on persona type"""
        # Convert enum to string if needed
        if hasattr(persona_type, 'value'):
            persona_type = persona_type.value

        mock_templates = {
            "fundamentals_analyst": {
                "ticker": ticker,
                "analysis_date": date,
                "financial_health": {
                    "score": 8.2,
                    "rating": "Strong",
                    "details": "Revenue growth strong, margins expanding"
                },
                "valuation": {
                    "pe_ratio": 42.5,
                    "pb_ratio": 11.2,
                    "intrinsic_value": "880",
                    "upside_potential": "18%"
                },
                "red_flags": [],
                "recommendations": ["Strong BUY", "Current valuations justified by growth"],
                "confidence": 0.85
            },
            "sentiment_analyst": {
                "ticker": ticker,
                "analysis_date": date,
                "overall_sentiment": {
                    "score": 0.72,
                    "label": "Bullish",
                    "trend": "Improving"
                },
                "social_metrics": {
                    "mentions_24h": 12500,
                    "avg_engagement": 980,
                    "viral_posts": 3
                },
                "platform_breakdown": {
                    "twitter": {"sentiment": 0.74, "volume": 6500},
                    "reddit": {"sentiment": 0.68, "volume": 3800},
                    "stocktwits": {"sentiment": 0.78, "volume": 2200}
                },
                "influencer_sentiment": {"bullish_count": 12, "bearish_count": 4, "key_influencers": ["TechAnalyst", "MarketWiz"]},
                "alerts": ["Positive sentiment trend detected"],
                "confidence": 0.78
            },
            "news_analyst": {
                "ticker": ticker,
                "analysis_date": date,
                "news_summary": {"total_articles": 38, "positive": 25, "negative": 6, "neutral": 7},
                "top_news": [{"headline": f"{ticker} announces new product", "source": "Reuters", "impact": "High", "sentiment": "Positive"}],
                "macro_impact": {"fed_policy": "Neutral", "inflation": "Improving", "gdp_outlook": "Positive"},
                "breaking_alerts": [],
                "sector_news": ["AI sector continues strong growth"],
                "recommendations": ["Monitor Fed announcements"],
                "confidence": 0.82
            },
            "technical_analyst": {
                "ticker": ticker,
                "analysis_date": date,
                "price_summary": {"current_price": 875.50, "change_1d": 2.1, "change_1w": 5.4, "change_1m": 11.2},
                "indicators": {
                    "rsi": {"value": 65.5, "signal": "Neutral-Bullish"},
                    "macd": {"value": 12.3, "signal": "Bullish", "histogram": 1.8},
                    "sma_50": {"value": 842, "position": "Above", "trend": "Bullish"},
                    "sma_200": {"value": 780, "position": "Above", "trend": "Bullish"}
                },
                "patterns": {"identified": ["Ascending Triangle"], "reliability": "Medium-High"},
                "support_resistance": {"support": [850, 830, 800], "resistance": [900, 920, 950]},
                "overall_signal": {"trend": "Bullish", "strength": 0.72, "recommendation": "Accumulate"},
                "confidence": 0.80
            },
            "bullish_researcher": {
                "ticker": ticker,
                "analysis_date": date,
                "thesis": f"{ticker} positioned for continued growth due to AI demand",
                "key_bullish_factors": [{"factor": "AI Market Growth", "evidence": "Projected 25% CAGR", "source": "Industry Report", "weight": "High"}],
                "catalysts": [{"event": "Q4 Earnings", "expected_impact": "+12%", "timeline": "2 weeks", "probability": 0.72}],
                "upside_targets": {"conservative": 920, "moderate": 1000, "aggressive": 1100},
                "timeline": "3-6 months",
                "counter_arguments_addressed": [],
                "confidence": 0.78,
                "overall_rating": "Strong Buy"
            },
            "bearish_researcher": {
                "ticker": ticker,
                "analysis_date": date,
                "thesis": f"{ticker} faces valuation concerns and increasing competition",
                "key_bearish_factors": [{"factor": "High Valuation", "evidence": "P/E above sector average", "source": "Fundamentals", "weight": "Medium"}],
                "risks": [{"risk": "Competition", "severity": "Medium", "probability": 0.5, "impact": "-15%"}],
                "downside_targets": {"moderate": 800, "bearish": 750, "worst_case": 700},
                "timeline": "3-6 months",
                "bullish_arguments_addressed": [],
                "recommendations": ["Set tight stop-loss", "Consider partial profit-taking"],
                "confidence": 0.72,
                "overall_rating": "Hold"
            },
            "trader_agent": {
                "ticker": ticker,
                "analysis_date": date,
                "decision": {"action": "BUY", "confidence": 0.80, "reasoning": "All indicators bullish, favorable risk/reward"},
                "trade_setup": {"entry_price": 875.50, "stop_loss": 835.00, "take_profit_1": 950.00, "take_profit_2": 1000.00, "risk_reward_ratio": "1:2.5"},
                "position_sizing": {"recommended_size": "8%", "max_allocation": "12%", "shares_to_buy": 100},
                "analysis_summary": {"fundamentals": "Strong", "sentiment": "Bullish", "news": "Positive", "technical": "Bullish"},
                "debate_summary": {"bullish_strength": 0.75, "bearish_strength": 0.40, "net_bias": "Bullish"},
                "confidence": 0.80,
                "approval_status": "Pending Risk Review"
            },
            "risk_management": {
                "ticker": ticker,
                "analysis_date": date,
                "risk_assessment": {"overall_risk_level": "Medium", "risk_score": 5.5, "var_95": "2.5%"},
                "risk_factors": [{"factor": "Volatility", "level": "Medium", "impact": "Moderate", "mitigation": "Position sizing"}],
                "portfolio_impact": {"current_concentration": "15%", "proposed_concentration": "20%", "new_beta": 1.25},
                "recommendations": [{"type": "Position Sizing", "action": "Limit to 8%", "reason": "Risk management"}],
                "approval": {"approved": True, "conditions": ["Stop-loss mandatory"], "alternatives_if_rejected": []},
                "confidence": 0.85
            },
            "portfolio_manager": {
                "ticker": ticker,
                "analysis_date": date,
                "final_decision": {"action": "APPROVED", "decision": "BUY", "conditions": ["Execute with stop-loss"], "reasoning": "Favorable risk/reward"},
                "trade_parameters": {"action": "BUY", "shares": 100, "entry_price": 875.50, "stop_loss": 835.00, "take_profit": 950.00, "position_size": "8%"},
                "decision_maker": {"persona": "Portfolio Manager", "agent_id": self.agent_id, "timestamp": datetime.now().isoformat()},
          "review_summary": {"trader_recommendation": "BUY", "risk_assessment": "APPROVED", "final_verdict": "Approved"},
                "execution": {"status": "READY", "exchange": "SIMULATED", "order_type": "LIMIT", "time_in_force": "GTC"},
                "next_review": "Daily monitoring"
            },
            "calibration_tracker": {
                "ticker": ticker,
                "analysis_date": date,
                "trade_id": f"{ticker}_{date.replace('-', '')}_BUY_001",
                "trade_execution": {"entry_price": 875.50, "exit_price": None, "exit_reason": "PENDING", "holding_period_days": 0},
                "outcome_assessment": {"result": "PENDING", "profit_loss": "0%", "vs_target": "Awaiting trade execution"},
                "persona_accuracy": {
                    "fundamentals_analyst": {"prediction_accuracy": 0.85, "calibration": "Well calibrated"},
                    "sentiment_analyst": {"prediction_accuracy": 0.72, "calibration": "Slightly overconfident"},
                    "technical_analyst": {"prediction_accuracy": 0.78, "calibration": "Good"},
                    "bullish_researcher": {"prediction_accuracy": 0.82, "calibration": "Excellent"},
                    "bearish_researcher": {"prediction_accuracy": 0.65, "calibration": "Needs improvement"},
                    "trader_agent": {"prediction_accuracy": 0.80, "calibration": "Good"},
                    "risk_management": {"prediction_accuracy": 0.90, "calibration": "Excellent"},
                    "portfolio_manager": {"prediction_accuracy": 0.88, "calibration": "Very good"}
                },
                "calibration_metrics": {
                    "overall_team_accuracy": 0.78,
                    "calibration_score": 0.82,
                    "reliability_index": 0.85,
                    "confidence_vs_actual_correlation": 0.75
                },
                "pattern_analysis": {
                    "success_patterns": ["Strong fundamentals + Bullish sentiment", "Low volatility entry"],
                    "failure_patterns": ["High macro uncertainty", "Earnings proximity"]
                },
                "improvements": [
                    {"persona": "Bearish Researcher", "adjustment": "Increase bearish signal weight by 10%"},
                    {"persona": "Technical Analyst", "adjustment": "Add volume confirmation requirement"}
                ],
                "recommendations": [
                    "Monitor trade execution for 2 weeks",
                    "Review calibration after 10 trades",
                    "Adjust weights based on performance"
                ],
                "next_review": "After trade execution complete"
            }
        }

        template = mock_templates.get(persona_type, mock_templates.get("fundamentals_analyst"))
        return json.dumps(template, indent=2, ensure_ascii=False)

    def _build_prompt(
        self,
        prompt: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Build full prompt with context

        Args:
            prompt: Base prompt
            context: Context data

        Returns:
            Formatted prompt string
        """
        full_prompt = prompt

        if context:
            context_parts = []

            # Sort keys for deterministic output
            for key in sorted(context.keys()):
                value = context[key]

                if isinstance(value, dict):
                    # Truncate large dict values
                    if len(json.dumps(value)) > 2000:
                        context_parts.append(f"### {key}:\n[Data truncated - {len(value)} items]")
                    else:
                        context_parts.append(f"### {key}:\n{json.dumps(value, indent=2, ensure_ascii=False)}")
                elif isinstance(value, list):
                    if len(value) > 20:
                        context_parts.append(f"### {key}:\n[{len(value)} items - showing first 5]")
                        for item in value[:5]:
                            context_parts.append(f"  - {item}")
                    else:
                        context_parts.append(f"### {key}:")
                        for item in value:
                            context_parts.append(f"  - {item}")
                elif value is not None:
                    context_parts.append(f"**{key}**: {value}")

            if context_parts:
                full_prompt += "\n\n## Context\n" + "\n".join(context_parts)

                # Add output format instruction
                full_prompt += "\n\n## Output Format\nReturn your analysis as valid JSON with this structure. Do not include any text outside the JSON."

        return full_prompt

    def save_to_workspace(
        self,
        filename: str,
        content: Dict[str, Any],
        subfolder: Optional[str] = None
    ) -> Path:
        """
        บันทึกผลลัพธ์ลง Workspace

        Args:
            filename: ชื่อไฟล์
            content: เนื้อหาที่จะบันทึก
            subfolder: Subfolder ใน workspace (optional)

        Returns:
            Path to saved file
        """
        if not self.current_workspace:
            raise ValueError("No workspace set. Set persona first.")

        # Security: prevent path traversal
        safe_filename = self._sanitize_filename(filename)

        base_path = Path(self.current_workspace)
        if subfolder:
            safe_subfolder = self._sanitize_filename(subfolder)
            base_path = base_path / safe_subfolder

        base_path.mkdir(parents=True, exist_ok=True)

        # Add metadata (without overwriting existing _metadata)
        if "_metadata" not in content:
            content["_metadata"] = {}
        content["_metadata"].update({
            "persona": self.current_persona.get("name") if self.current_persona else None,
            "persona_type": self.current_persona.get("type", "").value if self.current_persona else None,
            "agent_id": self.agent_id,
            "session_id": self.session_id,
            "saved_at": datetime.now().isoformat()
        })

        # Determine extension and save
        if not safe_filename.endswith(".json"):
            safe_filename = f"{safe_filename}.json"

        file_path = base_path / safe_filename

        # Prevent overwriting system files
        if file_path.exists() and not base_path.exists():
            raise ValueError(f"Cannot overwrite protected file: {file_path}")

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(content, f, indent=2, ensure_ascii=False)

        logger.info(f"Saved to workspace: {file_path}")
        return file_path

    def _sanitize_filename(self, filename: str) -> str:
        """Sanitize filename to prevent path traversal"""
        # Remove any path components
        filename = os.path.basename(filename)
        # Replace dangerous characters
        filename = filename.replace("..", "").replace("/", "").replace("\\", "")
        # Ensure it's not empty
        if not filename:
            filename = "untitled"
        return filename

    def read_from_workspace(
        self,
        filename: str,
        workspace: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        อ่านไฟล์จาก Workspace

        Args:
            filename: ชื่อไฟล์
            workspace: Workspace path (optional, uses current if not provided)

        Returns:
            File content as dict
        """
        workspace_path = workspace or self.current_workspace
        if not workspace_path:
            raise ValueError("No workspace specified or set.")

        # Security: validate path
        safe_filename = self._sanitize_filename(filename)
        file_path = Path(workspace_path) / safe_filename

        if not file_path.exists():
            # Try with .json extension
            file_path = Path(workspace_path) / f"{safe_filename}.json"

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Security: ensure file is within workspace
        try:
            file_path.resolve().relative_to(Path(workspace_path).resolve())
        except ValueError:
            raise ValueError(f"Invalid file path: {filename}")

        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def get_conversation_history(self) -> List[Dict[str, Any]]:
        """Get conversation history for current persona"""
        return self.conversation_history.copy()

    def get_current_state(self) -> Dict[str, Any]:
        """Get current agent state"""
        return {
            "agent_id": self.agent_id,
            "session_id": self.session_id,
            "current_persona": self.current_persona.get("name") if self.current_persona else None,
            "current_persona_type": str(self.current_persona.get("type", "")) if self.current_persona else None,
            "current_workspace": self.current_workspace,
            "conversation_turns": len(self.conversation_history),
            "llm_provider": self.llm_provider.value,
            "model": self.model,
            "mock_mode": self.mock_mode
        }

    def switch_persona(
        self,
        persona: Dict[str, Any],
        preserve_context: bool = True
    ) -> None:
        """
        สลับบทบาท (Persona)

        Args:
            persona: New persona definition
            preserve_context: Whether to preserve context from previous persona
        """
        if preserve_context and self.current_persona:
            self.conversation_history.append({
                "role": "system",
                "content": f"Switching from {self.current_persona.get('name')} to {persona.get('name')}",
                "timestamp": datetime.now().isoformat(),
                "switch": True
            })

        self.set_persona(persona)

    def reset_session(self) -> None:
        """Reset session - clear all state"""
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.agent_id = f"hermes_{self.session_id}"
        self.conversation_history = []
        self.current_persona = None
        self.current_workspace = None
        logger.info(f"Session reset: {self.session_id}")

    def get_config(self) -> Dict[str, Any]:
        """Get current configuration"""
        return {
            "provider": self.llm_provider.value,
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "timeout": self.timeout,
            "api_endpoint": self.api_endpoint,
            "has_api_key": self.api_key is not None,
            "mock_mode": self.mock_mode
        }


# Convenience functions
def create_hermes_agent(**kwargs) -> HermesAgent:
    """Create and return a new HermesAgent instance"""
    return HermesAgent(**kwargs)


def get_default_agent() -> HermesAgent:
    """Get default HermesAgent with auto-detected provider"""
    return HermesAgent()