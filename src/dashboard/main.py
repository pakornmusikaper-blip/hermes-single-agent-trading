"""
Hermes Single-Agent Trading Dashboard
FastAPI-based web dashboard for the trading workflow
"""

import asyncio
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

import sys
# Add parent to path for imports
_dashboard_dir = Path(__file__).parent
_project_root = _dashboard_dir.parent.parent.parent
sys.path.insert(0, str(_project_root))

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.hermes_agent import HermesAgent
from src.persona_manager import PersonaManager
from src.trading_workflow import TradingWorkflow
from src.persona_definitions import PERSONA_DEFINITIONS, PERSONA_REGISTRY, WORKFLOW_ORDER, PersonaType
from src.feedback import FeedbackOrchestrator

# ============================================================================
# FastAPI App Setup
# ============================================================================

app = FastAPI(
    title="Hermes Single-Agent Trading Dashboard",
    description="AI-powered trading analysis with 10 personas",
    version="1.0.0"
)

# Mount static files
_static_dir = _dashboard_dir / "static"
_static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(_static_dir)), name="static")

# ============================================================================
# In-Memory State
# ============================================================================

# Store active analysis sessions
_sessions: dict[str, dict] = {}

# Store WebSocket connections per session
_ws_connections: dict[str, list[WebSocket]] = {}

# Feedback system orchestrator
_orchestrator: Optional[FeedbackOrchestrator] = None


def get_orchestrator() -> FeedbackOrchestrator:
    """Lazy-init orchestrator (needs project_root set first)."""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = FeedbackOrchestrator(workspace_dir=str(_project_root / "workspaces"))
    return _orchestrator


# ============================================================================
# Pydantic Models
# ============================================================================

class AnalysisRequest(BaseModel):
    ticker: str
    date: Optional[str] = None
    depth: int = 2
    dry_run: bool = True


class AnalysisResponse(BaseModel):
    session_id: str
    status: str
    message: str


# Feedback system models
class OpenTradeRequest(BaseModel):
    session_id: Optional[str] = None  # Optional: from completed analysis session
    action: Optional[str] = None      # BUY / SELL (standalone mode)
    ticker: Optional[str] = None     # e.g. GLD (standalone mode)
    confidence: Optional[float] = None
    entry_price: Optional[float] = None   # (standalone mode)
    stop_loss: Optional[float] = None
    take_profit_1: Optional[float] = None
    take_profit_2: Optional[float] = None
    reasoning: Optional[str] = None


class CloseTradeRequest(BaseModel):
    trade_id: str
    exit_price: float
    reason: str = "MANUAL"  # STOP_LOSS, TAKE_PROFIT, TIME_EXIT, MANUAL
    predicted_correct: Optional[bool] = None


# ============================================================================
# SSE / WebSocket Helpers
# ============================================================================

def broadcast(session_id: str, event: str, data: dict):
    """Broadcast event to all WebSocket clients for a session."""
    if session_id in _ws_connections:
        payload = json.dumps({"event": event, "data": data})
        for ws in _ws_connections[session_id]:
            try:
                asyncio.create_task(ws.send_text(payload))
            except Exception:
                pass


# ============================================================================
# Dashboard Routes
# ============================================================================

@app.get("/", response_class=HTMLResponse)
async def dashboard_home():
    """Serve the main dashboard HTML."""
    html_path = _dashboard_dir / "templates" / "index.html"
    if html_path.exists():
        return HTMLResponse(content=html_path.read_text(encoding="utf-8"))
    return HTMLResponse(content=_generate_fallback_html())


def _generate_fallback_html() -> str:
    """Fallback HTML if template not found."""
    personas = list(PERSONA_DEFINITIONS.items())
    phases = [
        {
            "name": "Analysis",
            "icon": "🔍",
            "color": "#3498db",
            "personas": ["fundamentals_analyst", "sentiment_analyst", "news_analyst", "technical_analyst"]
        },
        {
            "name": "Research",
            "icon": "📚",
            "color": "#27ae60",
            "personas": ["bullish_researcher", "bearish_researcher", "trader_agent"]
        },
        {
            "name": "Decision",
            "icon": "⚖️",
            "color": "#e74c3c",
            "personas": ["risk_management", "portfolio_manager"]
        },
        {
            "name": "Calibration",
            "icon": "🎯",
            "color": "#9b59b6",
            "personas": ["calibration_tracker"]
        },
    ]

    persona_cards = ""
    for key, p in personas:
        persona = PERSONA_DEFINITIONS.get(key, {})
        icon = persona.get("icon", "❓")
        name = persona.get("name", key)
        name_th = persona.get("name_th", "")
        desc = persona.get("description", "")[:80]
        color = persona.get("color", "#888888")
        persona_cards += f"""
        <div class="persona-card" style="border-left: 4px solid {color};">
            <div class="persona-header">
                <span class="persona-icon">{icon}</span>
                <span class="persona-name">{name}</span>
            </div>
            <div class="persona-name-th">{name_th}</div>
            <div class="persona-desc">{desc}</div>
            <div class="persona-workspace">{key}</div>
        </div>
        """

    phase_sections = ""
    for phase in phases:
        phase_personas = ""
        for pkey in phase["personas"]:
            p = PERSONA_DEFINITIONS.get(pkey, {})
            icon = p.get("icon", "❓")
            name = p.get("name", pkey)
            phase_personas += f'<div class="phase-persona"><span class="phase-persona-icon">{icon}</span><span>{name}</span></div>'
        phase_sections += f"""
        <div class="phase-section" style="border-top: 3px solid {phase['color']};">
            <div class="phase-title">{phase['icon']} {phase['name']}</div>
            <div class="phase-personas">{phase_personas}</div>
        </div>
        """

    return f"""<!DOCTYPE html>
<html lang="th">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Hermes Trading Dashboard</title>
<style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #0f1419; color: #e7e9ea; min-height: 100vh; }}
.header {{ background: #1a1f25; padding: 20px 30px; border-bottom: 1px solid #2f3336; }}
.header h1 {{ color: #1d9bf0; font-size: 24px; }}
.header p {{ color: #71767b; font-size: 14px; margin-top: 4px; }}
.main {{ max-width: 1400px; margin: 0 auto; padding: 20px; }}
.input-section {{ background: #1a1f25; border-radius: 12px; padding: 24px; margin-bottom: 24px; border: 1px solid #2f3336; }}
.input-section h2 {{ color: #e7e9ea; margin-bottom: 16px; font-size: 18px; }}
.input-row {{ display: flex; gap: 12px; flex-wrap: wrap; align-items: end; }}
.input-group {{ flex: 1; min-width: 150px; }}
.input-group label {{ display: block; color: #71767b; font-size: 12px; margin-bottom: 6px; }}
.input-group input, .input-group select {{ width: 100%; padding: 10px 12px; background: #2f3336; border: 1px solid #3f4448; border-radius: 8px; color: #e7e9ea; font-size: 14px; }}
.btn-analyze {{ padding: 12px 32px; background: #1d9bf0; color: white; border: none; border-radius: 8px; font-size: 16px; font-weight: bold; cursor: pointer; }}
.btn-analyze:hover {{ background: #1a8cd8; }}
.btn-analyze:disabled {{ background: #3f4448; cursor: not-allowed; }}
.status-bar {{ background: #1a1f25; border-radius: 12px; padding: 16px 24px; margin-bottom: 24px; border: 1px solid #2f3336; display: none; }}
.status-bar.active {{ display: block; }}
.status-bar h3 {{ color: #e7e9ea; margin-bottom: 12px; font-size: 16px; }}
.progress-container {{ background: #2f3336; border-radius: 8px; height: 8px; overflow: hidden; margin-bottom: 8px; }}
.progress-bar {{ height: 100%; background: linear-gradient(90deg, #1d9bf0, #1a8cd8); width: 0%; transition: width 0.3s; border-radius: 8px; }}
.progress-text {{ color: #71767b; font-size: 13px; }}
.phase-section {{ background: #1a1f25; border-radius: 12px; padding: 16px 24px; margin-bottom: 16px; border: 1px solid #2f3336; }}
.phase-title {{ color: #e7e9ea; font-size: 16px; font-weight: bold; margin-bottom: 12px; display: flex; align-items: center; gap: 8px; }}
.phase-personas {{ display: flex; flex-wrap: wrap; gap: 8px; }}
.phase-persona {{ background: #2f3336; padding: 6px 12px; border-radius: 20px; font-size: 13px; display: flex; align-items: center; gap: 6px; }}
.phase-persona.completed {{ background: #1a4d2e; }}
.phase-persona.active {{ background: #1d3a5f; border: 1px solid #1d9bf0; }}
.phase-persona.pending {{ opacity: 0.5; }}
.persona-card {{ background: #1a1f25; border-radius: 12px; padding: 16px; margin-bottom: 12px; border: 1px solid #2f3336; }}
.persona-header {{ display: flex; align-items: center; gap: 10px; margin-bottom: 6px; }}
.persona-icon {{ font-size: 24px; }}
.persona-name {{ color: #e7e9ea; font-weight: bold; font-size: 15px; }}
.persona-name-th {{ color: #71767b; font-size: 13px; margin-bottom: 6px; }}
.persona-desc {{ color: #8899a6; font-size: 13px; line-height: 1.4; }}
.persona-workspace {{ color: #3f4448; font-size: 11px; margin-top: 8px; font-family: monospace; }}
.results-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(350px, 1fr)); gap: 16px; margin-top: 24px; }}
.result-card {{ background: #1a1f25; border-radius: 12px; padding: 20px; border: 1px solid #2f3336; }}
.result-card h4 {{ color: #e7e9ea; margin-bottom: 12px; font-size: 15px; display: flex; align-items: center; gap: 8px; }}
.result-card pre {{ background: #0f1419; padding: 12px; border-radius: 8px; overflow-x: auto; font-size: 12px; color: #8899a6; max-height: 300px; overflow-y: auto; }}
.decision-box {{ background: #1a1f25; border-radius: 12px; padding: 24px; border: 2px solid #1d9bf0; margin-top: 24px; text-align: center; }}
.decision-box h3 {{ color: #e7e9ea; margin-bottom: 16px; }}
.decision-action {{ font-size: 32px; font-weight: bold; color: #1d9bf0; margin-bottom: 12px; }}
.decision-reasoning {{ color: #8899a6; font-size: 14px; line-height: 1.6; }}
.grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
@media (max-width: 900px) {{ .grid-2 {{ grid-template-columns: 1fr; }} }}
</style>
</head>
<body>
<div class="header">
    <h1>🔷 Hermes Single-Agent Trading Dashboard</h1>
    <p>One Agent • 10 Personas • Powered by MiniMax</p>
</div>
<div class="main">
    <div class="input-section">
        <h2>📊 เริ่มวิเคราะห์</h2>
        <div class="input-row">
            <div class="input-group">
                <label>Ticker</label>
                <input type="text" id="ticker" value="AAPL" placeholder="NVDA, TSLA, etc.">
            </div>
            <div class="input-group">
                <label>Date</label>
                <input type="date" id="date" value="{datetime.now().strftime('%Y-%m-%d')}">
            </div>
            <div class="input-group">
                <label>Depth</label>
                <select id="depth">
                    <option value="1">1 - Shallow</option>
                    <option value="2" selected>2 - Normal</option>
                    <option value="3">3 - Deep</option>
                </select>
            </div>
            <button class="btn-analyze" id="btnAnalyze" onclick="startAnalysis()">🔍 วิเคราะห์</button>
        </div>
    </div>

    <div class="status-bar" id="statusBar">
        <h3 id="statusTitle">กำลังวิเคราะห์...</h3>
        <div class="progress-container">
            <div class="progress-bar" id="progressBar"></div>
        </div>
        <div class="progress-text" id="progressText">เตรียมตัว...</div>
    </div>

    <div class="grid-2">
        <div>
            <h3 style="color:#e7e9ea;margin-bottom:12px;">📋 Workflow Phases</h3>
            {phase_sections}
        </div>
        <div>
            <h3 style="color:#e7e9ea;margin-bottom:12px;">👥 10 Personas</h3>
            {persona_cards}
        </div>
    </div>

    <div id="resultsSection" style="display:none;">
        <h3 style="color:#e7e9ea;margin:24px 0 16px;">📊 ผลลัพธ์</h3>
        <div class="results-grid" id="resultsGrid"></div>
        <div class="decision-box" id="decisionBox">
            <h3>🎯 การตัดสินใจสุดท้าย</h3>
            <div class="decision-action" id="decisionAction"></div>
            <div class="decision-reasoning" id="decisionReasoning"></div>
        </div>
    </div>
</div>

<script>
let currentSession = null;
let ws = null;

async function startAnalysis() {{
    const ticker = document.getElementById('ticker').value.toUpperCase();
    const date = document.getElementById('date').value;
    const depth = parseInt(document.getElementById('depth').value);
    const btn = document.getElementById('btnAnalyze');

    if (!ticker) {{ alert('กรุณาใส่ ticker'); return; }}

    btn.disabled = true;
    btn.textContent = 'กำลังวิเคราะห์...';

    // Reset UI
    document.getElementById('statusBar').classList.add('active');
    document.getElementById('resultsSection').style.display = 'none';
    document.getElementById('progressBar').style.width = '0%';
    document.getElementById('progressText').textContent = 'เริ่มต้น...';

    try {{
        const response = await fetch('/api/analyze', {{
            method: 'POST',
            headers: {{ 'Content-Type': 'application/json' }},
            body: JSON.stringify({{ ticker, date, depth, dry_run: true }})
        }});

        const data = await response.json();
        currentSession = data.session_id;

        // Connect WebSocket for progress
        connectWebSocket(currentSession);
    }} catch (err) {{
        alert('Error: ' + err.message);
        btn.disabled = false;
        btn.textContent = '🔍 วิเคราะห์';
    }}
}}

function connectWebSocket(sessionId) {{
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    ws = new WebSocket(`${{protocol}}//${{window.location.host}}/ws/${{sessionId}}`);

    ws.onmessage = (event) => {{
        const msg = JSON.parse(event.data);
        handleEvent(msg.event, msg.data);
    }};

    ws.onclose = () => {{ console.log('WebSocket closed'); }};
    ws.onerror = (e) => {{ console.error('WebSocket error', e); }};
}}

function handleEvent(event, data) {{
    if (event === 'phase_start') {{
        document.getElementById('statusTitle').textContent = data.phase || 'กำลังวิเคราะห์...';
    }}
    else if (event === 'persona_complete') {{
        document.getElementById('progressText').textContent = `✓ ${{data.persona}} (${{data.progress}})`;
        const pct = Math.round((data.progress.split('/')[0] / 10) * 100);
        document.getElementById('progressBar').style.width = pct + '%';
    }}
    else if (event === 'completed') {{
        document.getElementById('progressText').textContent = 'เสร็จสมบูรณ์!';
        document.getElementById('progressBar').style.width = '100%';
        document.getElementById('statusTitle').textContent = 'วิเคราะห์เสร็จสมบูรณ์';
        document.getElementById('btnAnalyze').disabled = false;
        document.getElementById('btnAnalyze').textContent = '🔍 วิเคราะห์อีกครั้ง';
        showResults(data);
    }}
    else if (event === 'error') {{
        document.getElementById('progressText').textContent = '❌ Error: ' + data.message;
        document.getElementById('btnAnalyze').disabled = false;
        document.getElementById('btnAnalyze').textContent = '🔍 วิเคราะห์';
    }}
}}

function showResults(data) {{
    document.getElementById('resultsSection').style.display = 'block';
    const grid = document.getElementById('resultsGrid');
    grid.innerHTML = '';

    const state = data.workflow_state || {{}};
    const completed = state.completed_personas || [];
    const results = state.results || {{}};

    for (const [key, result] of Object.entries(results)) {{
        if (!result || result.status === 'error') continue;
        const persona = PERSONA_DEFINITIONS[key] || {{}};
        const icon = persona.icon || '❓';
        const name = persona.name || key;
        const color = persona.color || '#888888';

        let content = '';
        if (typeof result === 'object') {{
            if (result.final_decision) {{
                content = JSON.stringify(result.final_decision, null, 2);
            }} else if (result.raw_content) {{
                content = result.raw_content.substring(0, 500) + '...';
            }} else {{
                content = JSON.stringify(result, null, 2).substring(0, 500) + '...';
            }}
        }} else {{
            content = String(result).substring(0, 500);
        }}

        const card = document.createElement('div');
        card.className = 'result-card';
        card.innerHTML = `<h4 style="border-left: 4px solid ${{color}}; padding-left: 10px;">${{icon}} ${{name}}</h4><pre>${{content}}</pre>`;
        grid.appendChild(card);
    }}

    // Show final decision
    const decision = data.decision?.final_decision || data.decision || {{}};
    document.getElementById('decisionAction').textContent = decision.action || 'N/A';
    document.getElementById('decisionReasoning').textContent = decision.reasoning || decision.notes || '';
}}

// Load persona definitions for client-side reference
const PERSONA_DEFINITIONS = {json.dumps({k: {"name": v.get("name"), "icon": v.get("icon"), "color": v.get("color"), "name_th": v.get("name_th"), "description": v.get("description")} for k, v in PERSONA_DEFINITIONS.items()})};
</script>
</body>
</html>"""


# ============================================================================
# API Routes
# ============================================================================

@app.post("/api/analyze", response_model=AnalysisResponse)
async def create_analysis(req: AnalysisRequest):
    """Start a new analysis session."""
    session_id = str(uuid.uuid4())[:8]

    # Initialize session
    _sessions[session_id] = {
        "session_id": session_id,
        "ticker": req.ticker.upper(),
        "date": req.date or datetime.now().strftime("%Y-%m-%d"),
        "depth": req.depth,
        "dry_run": req.dry_run,
        "status": "starting",
        "results": None,
        "error": None
    }
    _ws_connections[session_id] = []

    # Start background analysis
    asyncio.create_task(_run_analysis(session_id, req))

    return AnalysisResponse(
        session_id=session_id,
        status="started",
        message=f"Analysis started for {req.ticker}"
    )


async def _run_analysis(session_id: str, req: AnalysisRequest):
    """Run the full trading workflow in background."""
    try:
        # Initialize components
        hermes = HermesAgent()
        persona_manager = PersonaManager(
            persona_dir=str(_project_root / "personas"),
            workspace_dir=str(_project_root / "workspaces")
        )
        workflow = TradingWorkflow(hermes, persona_manager)

        # Progress callback for WebSocket broadcast
        def progress_callback(phase: str, data: dict):
            broadcast(session_id, phase, data)

        _sessions[session_id]["status"] = "running"

        # Run analysis
        result = await workflow.analyze_and_trade(
            ticker=req.ticker.upper(),
            date=req.date,
            depth=req.depth,
            dry_run=req.dry_run,
            callback=progress_callback
        )

        _sessions[session_id]["status"] = "completed"
        _sessions[session_id]["results"] = result

        broadcast(session_id, "completed", result)

    except Exception as e:
        _sessions[session_id]["status"] = "error"
        _sessions[session_id]["error"] = str(e)
        broadcast(session_id, "error", {"message": str(e)})


@app.get("/api/session/{session_id}")
async def get_session(session_id: str):
    """Get session status and results."""
    if session_id not in _sessions:
        return JSONResponse({"error": "Session not found"}, status_code=404)
    return _sessions[session_id]


@app.get("/api/status")
async def get_status():
    """Get overall system status."""
    return {
        "active_sessions": len(_sessions),
        "personas_count": len(PERSONA_DEFINITIONS),
        "provider": "minimax",
        "model": "MiniMax-M2.7",
        "workflow_order": [p.value for p in WORKFLOW_ORDER]
    }


# ============================================================================
# WebSocket Route
# ============================================================================

@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket for real-time progress updates."""
    if session_id not in _ws_connections:
        _ws_connections[session_id] = []
    _ws_connections[session_id].append(websocket)

    try:
        await websocket.accept()
        # Send initial state if already available
        if session_id in _sessions:
            await websocket.send_json({
                "event": "connected",
                "data": {"session_id": session_id, "status": _sessions[session_id]["status"]}
            })

        # Keep connection alive
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                # Echo back as pong
                if data == "ping":
                    await websocket.send_text("pong")
            except asyncio.TimeoutError:
                # Send heartbeat
                try:
                    await websocket.send_json({"event": "heartbeat", "data": {}})
                except Exception:
                    break
    except WebSocketDisconnect:
        pass
    finally:
        if session_id in _ws_connections:
            _ws_connections[session_id] = [ws for ws in _ws_connections[session_id] if ws != websocket]


# ============================================================================
# Feedback System Endpoints — Closed-Loop
# ============================================================================

@app.get("/api/trades/open")
async def get_open_trades():
    """Get all open positions with current P&L"""
    orch = get_orchestrator()
    return orch.get_open_positions()


@app.get("/api/trades/history")
async def get_trade_history(limit: int = 50):
    """Get closed trade history"""
    orch = get_orchestrator()
    return {"trades": orch.journal.get_trade_history(limit=limit)}


@app.get("/api/trades/stats")
async def get_trade_stats():
    """Get journal statistics"""
    orch = get_orchestrator()
    return orch.journal.get_journal_stats()


@app.post("/api/trades/open")
async def open_trade(req: OpenTradeRequest):
    """
    Open a trade. Works two ways:
    1. From a completed analysis session (session_id + completed analysis)
    2. Standalone (action + ticker + entry_price directly in request body)
    """
    orch = get_orchestrator()
    session_id = req.session_id

    # ── PATH 1: From analysis session ───────────────────────────────────────
    if session_id and session_id in _sessions:
        session = _sessions[session_id]
        if session.get("status") == "completed":
            results = session.get("results", {})
            if results:
                pm_result = results.get("workflow_state", {}).get("results", {}).get("portfolio_manager", {})
                decision = pm_result.get("final_decision", {}) if isinstance(pm_result, dict) else {}
                if isinstance(decision, dict):
                    action = decision.get("action", "HOLD")
                    if action == "HOLD":
                        return {"message": "Decision was HOLD — no trade opened", "action": "HOLD"}
                    full_decision = {
                        "action": action,
                        "ticker": session.get("ticker"),
                        "confidence": results.get("workflow_state", {}).get("results", {}).get("trader_agent", {}).get("confidence", 0.5),
                        "reasoning": decision.get("reasoning", ""),
                        **decision
                    }
                    trade_id = orch.open_trade_from_decision(full_decision)
                    if trade_id:
                        return {"trade_id": trade_id, "status": "opened", "action": action, "ticker": session.get("ticker")}

    # ── PATH 2: Standalone manual trade ─────────────────────────────────────
    if req.action and req.ticker and req.entry_price:
        full_decision = {
            "action": req.action,
            "ticker": req.ticker,
            "confidence": req.confidence or 0.5,
            "entry_price": req.entry_price,
            "stop_loss": req.stop_loss,
            "take_profit_1": req.take_profit_1,
            "take_profit_2": req.take_profit_2,
            "reasoning": req.reasoning or "Manual trade"
        }
        trade_id = orch.open_trade_from_decision(full_decision)
        if trade_id:
            return {"trade_id": trade_id, "status": "opened", "action": req.action, "ticker": req.ticker}

    return JSONResponse({"error": "Could not open trade — provide session_id with completed analysis, or all standalone fields (action, ticker, entry_price)"}, status_code=400)


@app.post("/api/trades/close")
async def close_trade(req: CloseTradeRequest):
    """
    Close a trade and trigger calibration feedback.
    
    This is the key closed-loop step — closing a trade triggers:
    1. P&L calculation
    2. Weight adjustments via WeightManager
    """
    orch = get_orchestrator()
    result = orch.close_trade(
        trade_id=req.trade_id,
        exit_price=req.exit_price,
        reason=req.reason,
        predicted_correct=req.predicted_correct
    )
    return result


@app.get("/api/feedback/report")
async def get_feedback_report():
    """Get full feedback system status"""
    orch = get_orchestrator()
    return orch.get_feedback_report()


@app.get("/api/weights")
async def get_weights():
    """Get current persona weights"""
    orch = get_orchestrator()
    return orch.weights.get_weight_report()


@app.post("/api/weights/reset")
async def reset_weights():
    """Reset all persona weights to 1.0"""
    orch = get_orchestrator()
    orch.reset_weights()
    return {"message": "Weights reset to 1.0"}


# ============================================================================
# Entry Point
# ============================================================================

def run():
    """Run the dashboard server."""
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8765, log_level="info")


if __name__ == "__main__":
    run()
