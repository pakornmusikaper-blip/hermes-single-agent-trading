# Hermes Single-Agent Trading Framework

## ภาพรวม (Overview)

Hermes Single-Agent Trading Framework เป็นการปรับปรุงจาก TradingAgents โดยใช้ **Hermes Agent ตัวเดียว**ที่สามารถสวมบทบาทได้ 9 รูปแบบตามทีมวิเคราะห์และซื้อขายในองค์กรจริง แทนที่จะต้องใช้หลาย agent แยกกัน แต่ละบทบาทมี workspace แยกกันเพื่อรักษาความเป็นอิสระของข้อมูล

**หมายเหตุ**: Framework นี้ออกแบบสำหรับการวิจัยเท่านั้น ไม่ใช่คำแนะนำทางการเงินหรือการลงทุน

## สถาปัตยกรรม (Architecture)

### 9 บทบาทของ Hermes Agent

```
┌─────────────────────────────────────────────────────────────────┐
│                    HERMES AGENT (ตัวเดียว)                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            │
│  │ Fundamentals │  │  Sentiment  │  │    News    │   Analyst   │
│  │   Analyst    │  │   Analyst   │  │   Analyst  │    Team     │
│  └─────────────┘  └─────────────┘  └─────────────┘            │
│                                                                 │
│  ┌─────────────┐                                               │
│  │ Technical   │──────────────────────────────────────────┐    │
│  │   Analyst   │                                          │    │
│  └─────────────┘                                          │    │
│                                                           ▼    │
│  ┌─────────────┐  ┌─────────────┐        ┌─────────────┐    │
│  │   Bullish   │  │   Bearish   │        │    Trader   │    │
│  │ Researcher  │  │ Researcher  │        │    Agent    │    │
│  └─────────────┘  └─────────────┘        └─────────────┘    │
│       Researcher Team                        Trader          │
│                                                           ▲    │
│  ┌─────────────┐  ┌─────────────┐────────────────────────┘    │
│  │     Risk    │  │   Portfolio │                            │
│  │ Management  │  │   Manager   │                            │
│  └─────────────┘  └─────────────┘                            │
│       Risk Management Team                                    │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### รายละเอียดบทบาท

| บทบาท | Workspace | หน้าที่ |
|-------|-----------|---------|
| **Fundamentals Analyst** | `fundamentals/` | วิเคราะห์งบการเงินและตัวชี้วัดผลการดำเนินงาน |
| **Sentiment Analyst** | `sentiment/` | วิเคราะห์ Social Media และ Sentiment Scoring |
| **News Analyst** | `news/` | ติดตามข่าวโลกและตัวชี้วัดมหาภาค |
| **Technical Analyst** | `technical/` | ใช้ Technical Indicators (MACD, RSI) |
| **Bullish Researcher** | `bullish/` | ค้นหาเหตุผลและหลักฐานที่สนับสนุนการขึ้นของราคา |
| **Bearish Researcher** | `bearish/` | ค้นหาเหตุผลและหลักฐานที่สนับสนุนการลงของราคา |
| **Trader Agent** | `trader/` | ตัดสินใจซื้อขายจากรายงานของนักวิเคราะห์ |
| **Risk Management** | `risk_management/` | ประเมินความเสี่ยงพอร์ตโฟลิโอ |
| **Portfolio Manager** | `portfolio_manager/` | อนุมัติ/ปฏิเสธคำขอซื้อขาย |

## การติดตั้ง (Installation)

### ข้อกำหนดเบื้องต้น

- Python 3.13+
- Hermes CLI หรือ API Key
- หน่วยความจำ RAM อย่างน้อย 8GB
- พื้นที่ดิสก์ 2GB

### ขั้นตอนการติดตั้ง

```bash
# 1. Clone โปรเจค
git clone https://github.com/your-repo/hermes-single-agent-trading.git
cd hermes-single-agent-trading

# 2. สร้าง Virtual Environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# หรือ
.\venv\Scripts\activate  # Windows

# 3. ติดตั้ง Dependencies
pip install -r requirements.txt

# 4. ตั้งค่า Environment Variables
cp .env.example .env
# แก้ไข .env เพิ่ม API Keys ที่จำเป็น
```

### Environment Variables

```bash
# .env file
HERMES_API_KEY=your_hermes_api_key_here
OPENAI_API_KEY=your_openai_api_key_here  # Optional: fallback
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_key  # Optional
```

## การใช้งาน (Usage)

### ใช้งานผ่าน Python

```python
from src.hermes_agent import HermesAgent
from src.persona_manager import PersonaManager
from src.trading_workflow import TradingWorkflow

# สร้าง Hermes Agent
hermes = HermesAgent(api_key="your_api_key")

# สร้าง Persona Manager
persona_manager = PersonaManager(
    persona_dir="personas",
    workspace_dir="workspaces"
)

# สร้าง Trading Workflow
workflow = TradingWorkflow(hermes, persona_manager)

# วิเคราะห์และตัดสินใจซื้อขาย
result = workflow.analyze_and_trade(
    ticker="NVDA",
    date="2026-01-15",
    analysis_depth=2
)

print(result)
```

### ใช้งานผ่าน CLI

```bash
python -m src.cli.main --ticker NVDA --date 2026-01-15 --depth 2
```

### Interactive Mode

```bash
python -m src.cli.interactive
```

## โครงสร้างไฟล์ (File Structure)

```
hermes-single-agent-trading/
├── README.md                    # เอกสารหลัก
├── requirements.txt             # Dependencies
├── .env.example                 # ตัวอย่าง Environment Variables
├── LICENSE                      # Apache-2.0 License
│
├── src/
│   ├── __init__.py
│   ├── hermes_agent.py          # Hermes Agent Wrapper
│   ├── persona_manager.py        # จัดการบทบาทและ Workspace
│   ├── persona_definitions.py   # คำนิยามบทบาททั้ง 9
│   ├── trading_workflow.py       # Workflow การซื้อขาย
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── market_data.py        # เครื่องมือดึงข้อมูลตลาด
│   │   ├── technical_analysis.py # เครื่องมือวิเคราะห์ทางเทคนิค
│   │   └── sentiment.py          # เครื่องมือวิเคราะห์ Sentiment
│   ├── cli/
│   │   ├── __init__.py
│   │   ├── main.py               # CLI Entry Point
│   │   └── interactive.py        # Interactive Mode
│   └── utils/
│       ├── __init__.py
│       ├── logger.py             # Logging Utilities
│       └── config.py             # Configuration
│
├── personas/                    # คำนิยามบทบาท (JSON/YAML)
│   ├── fundamentals_analyst.json
│   ├── sentiment_analyst.json
│   ├── news_analyst.json
│   ├── technical_analyst.json
│   ├── bullish_researcher.json
│   ├── bearish_researcher.json
│   ├── trader_agent.json
│   ├── risk_management.json
│   └── portfolio_manager.json
│
├── workspaces/                  # Workspace แยกตามบทบาท
│   ├── fundamentals/            # งบการเงิน, รายงาน
│   ├── sentiment/               # Sentiment scores, trends
│   ├── news/                    # ข่าว, macroeconomic data
│   ├── technical/               # Charts, indicators
│   ├── bullish/                 # Bullish arguments
│   ├── bearish/                 # Bearish arguments
│   ├── trader/                  # Trading decisions
│   ├── risk_management/        # Risk assessments
│   └── portfolio_manager/       # Portfolio decisions
│
├── config/
│   └── default_config.json      # ค่าตั้งต้น
│
└── docs/
    ├── ARCHITECTURE.md          # รายละเอียดสถาปัตยกรรม
    ├── API_REFERENCE.md         # API Documentation
    └── PERSONA_GUIDE.md         # คู่มือบทบาท
```

## กระบวนการทำงาน (Workflow)

### Phase 1: การวิเคราะห์ (Analysis Phase)

```
1. Hermes + Fundamentals Analyst → วิเคราะห์งบการเงิน
2. Hermes + Sentiment Analyst → วิเคราะห์ Sentiment
3. Hermes + News Analyst → วิเคราะห์ข่าว
4. Hermes + Technical Analyst → วิเคราะห์ทางเทคนิค
```

### Phase 2: การวิจัย (Research Phase)

```
5. Hermes + Bullish Researcher → หาเหตุผลขาขึ้น
6. Hermes + Bearish Researcher → หาเหตุผลขาลง
7. Hermes + Trader Agent → รวมรายงาน → ตัดสินใจ
```

### Phase 3: การจัดการความเสี่ยง (Risk Phase)

```
8. Hermes + Risk Management → ประเมินความเสี่ยง
9. Hermes + Portfolio Manager → อนุมัติ/ปฏิเสธ
```

## การปรับแต่ง (Customization)

### เพิ่มบทบาทใหม่

```python
# สร้างไฟล์ persona ใหม่
new_persona = {
    "name": "Custom Analyst",
    "role": "custom_analyst",
    "workspace": "workspaces/custom",
    "system_prompt": "คุณคือนักวิเคราะห์...",
    "tools": ["search", "calculate", "analyze"],
    "output_format": "json"
}

# เพิ่มใน Persona Manager
persona_manager.add_persona(new_persona)
```

### แก้ไข System Prompt

แก้ไขไฟล์ใน `personas/*.json` เพื่อปรับแต่งพฤติกรรมของแต่ละบทบาท

## ความแตกต่างจาก TradingAgents ต้นฉบับ

| ด้าน | TradingAgents (เดิม) | Hermes Single-Agent (ใหม่) |
|------|----------------------|-----------------------------|
|จำนวน Agent| 9+ agents แยกกัน | 1 Hermes Agent สวมบทบาท |
|การจัดการ | ต้องจัดการ 9 process | จัดการ 1 process |
|ทรัพยากร | ใช้ RAM/CPU สูง | ใช้ทรัพยากรต่ำกว่า |
|Workspace | รวมกัน | แยกกันชัดเจน |
|การ Debug | ยาก (หลาย agent) | ง่ายกว่า (agent เดียว) |
|LLM Provider | รองรับหลายตัว | เน้น Hermes + fallback |

## Troubleshooting

### ปัญหาที่พบบ่อย

**1. Hermes API Key ไม่ถูกต้อง**
```bash
# ตรวจสอบ .env file
cat .env | grep HERMES_API_KEY
```

**2. Workspace permission error**
```bash
# แก้ไขสิทธิ์
chmod -R 755 workspaces/
```

**3. Memory Error**
```python
# ลดจำนวน debate rounds
config["max_debate_rounds"] = 1
```

## License

Apache License 2.0 - ดูไฟล์ `LICENSE` สำหรับรายละเอียด

## Citation

```bibtex
@misc{hermes2026trading,
      title={Hermes Single-Agent Trading Framework},
      author={MiniMax Agent},
      year={2026}
}
```

## Contact

สำหรับคำถามและการสนับสนุน กรุณาติดต่อผ่าน GitHub Issues
