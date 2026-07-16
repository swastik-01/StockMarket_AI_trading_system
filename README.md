# 🚀 StockMarket AI — Multi-Agent Option Trading System

[![Dashboard](https://img.shields.io/badge/Dashboard-Next.js%2015-black?style=for-the-badge&logo=next.js)](https://nextjs.org/)
[![Backend](https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
[![Database](https://img.shields.io/badge/Database-PostgreSQL%2016-336791?style=for-the-badge&logo=postgresql)](https://www.postgresql.org/)
[![Caching](https://img.shields.io/badge/Cache-Redis-DC382D?style=for-the-badge&logo=redis)](https://redis.io/)
[![License](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](LICENSE)

An advanced, production-grade AI-powered Indian stock market option chain prediction and execution system. Using a **multi-agent architecture**, it coordinates news gathering, sentiment scoring, technical analysis, option chain metrics (Greeks & Open Interest), risk constraints, and trade execution.

---

## 🏗️ System Architecture

The orchestrator manages the trading pipeline using a LangGraph-style workflow. Each step feeds structured context into the next.

```mermaid
flowchart TD
    A[Start Pipeline] --> B(Research Phase)
    
    subgraph Phase 1: Research
        B --> B1[News Analyst Agent]
        B --> B2[Option Chain Service]
    end
    
    B1 --> C(Analysis Phase)
    B2 --> C
    
    subgraph Phase 2: Analysis
        C --> C1[Sentiment Agent FinBERT]
        C --> C2[Technical Analyst Agent]
        C --> C3[OI Analysis Helper]
    end
    
    C1 --> D[Strategy Agent]
    C2 --> D
    C3 --> D
    
    subgraph Phase 3: Strategy
        D --> D1{Signal Generated?}
    end
    
    D1 -- HOLD / None --> E[Pipeline Idle]
    D1 -- BUY / SELL --> F(Risk Validation)
    
    subgraph Phase 4: Risk Check
        F --> F1[Risk Manager Agent]
        F1 --> F2{Risk Approved?}
    end
    
    F2 -- Rejected --> E
    F2 -- Approved --> G(Execution Phase)
    
    subgraph Phase 5: Execution
        G --> G1[Execution Agent]
        G1 --> G2{User Confirmed?}
        G2 -- No --> H[Awaiting User Confirmation]
        G2 -- Yes/Auto --> I[Broker API Order Placement]
    end
    
    I --> J[Monitor & Record Position]
```

---

## ✨ Features

- **Multi-Agent Engine**: Specialized, decoupled agents (News Analyst, Sentiment, Technical, Strategy, Risk, and Execution) built on an asynchronous event-driven design.
- **Real-Time Option Chain Analytics**: Automatic calculation of option Greeks (Delta $\Delta$, Gamma $\Gamma$, Theta $\Theta$, Vega $\nu$, Rho $\rho$), Implied Volatility (IV) surface mapping, and Open Interest (OI) build-up tracking.
- **Advanced Sentiment Classifier**: Combines FinBERT embeddings with Gemini LLM context analysis for high-precision news impact scoring on the Indian market.
- **Risk Management Firewall**: Enforces position-sizing limits, daily drawdown limits, and portfolio correlation safeguards before allowing any order to go through.
- **Broker Integrations**: Supports **Dhan** and **Angel One** API integrations, alongside a robust local **Paper Trading Simulator**.
- **Modern Glassmorphic Dashboard**: Real-time interactive UI built with Next.js, WebSockets, Tailwind-like styling, Recharts, and Lightweight Charts.

---

## 📂 Project Directory Structure

```
StockMarket_AI/
├── docker-compose.yml           # Multi-container service configuration
├── README.md                    # System documentation
├── backend/                     # FastAPI Service
│   ├── app/
│   │   ├── agents/              # AI Agents (Base, News, Sentiment, Tech, Strategy, Risk, Execution, Orchestrator)
│   │   ├── core/                # Config, Environment Settings, DB Connection
│   │   ├── models/              # DB Models & Schemas (SQLAlchemy, Pydantic)
│   │   ├── services/            # Broker Integrations & Option Chain Calculators
│   │   └── main.py              # REST API & WebSocket Entry Point
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
└── frontend/                    # Next.js Dashboard
    ├── src/
    │   ├── app/                 # Main entry page, layouts, styles
    │   └── components/          # Dashboard panels (Analytics, SignalCards, OptionChain, Portfolio, etc.)
    ├── Dockerfile
    └── package.json
```

---

## ⚙️ Environment Configuration

Copy `backend/.env.example` to `backend/.env` and update the settings:

| Category | Variable | Required | Description |
|---|---|---|---|
| **App** | `APP_ENV` | ✅ | Environment mode (`development` or `production`) |
| **Database** | `DATABASE_URL` | ✅ | Async connection string (e.g. PostgreSQL/Supabase) |
| **Cache** | `REDIS_URL` | ✅ | Redis service endpoint (for WebSocket messaging & caching) |
| **AI Providers**| `GOOGLE_API_KEY` | ✅ | Gemini API key for running LLM reasoning tasks |
| **Broker (Dhan)**| `DHAN_CLIENT_ID` | Optional | Dhan broker Client ID |
| | `DHAN_ACCESS_TOKEN` | Optional | Dhan developer access token |
| **Broker (Angel)**| `ANGEL_CLIENT_ID` | Optional | Angel One Client ID / Login Code |
| | `ANGEL_PASSWORD` | Optional | Angel One Client PIN/Password |
| | `ANGEL_TOTP_SECRET`| Optional | Secret for generating automated 2FA TOTP |
| **News APIs** | `FINNHUB_API_KEY` | Optional | Finnhub token for global market cues |
| | `NEWSAPI_KEY` | Optional | NewsAPI token for general news aggregation |
| **Trading Config**| `TRADING_MODE` | ✅ | `paper` (Simulator) or `live` (Direct Order Placement) |
| | `DEFAULT_CAPITAL` | ✅ | Starting virtual balance (default: `100000` INR) |
| | `MAX_POSITION_SIZE_PCT` | ✅ | Maximum capital allocated per trade (default: `10%`) |
| | `MAX_DAILY_LOSS_PCT`| ✅ | Maximum loss limit per day before halting (default: `3%`) |

---

## 🚀 Setup & Launch Guide

Ensure you have **Docker** installed, or Python 3.11+ and Node.js 18+ for manual installations.

### Method 1: Using Docker Compose (Recommended)

1. Clone this repository to your system.
2. Initialize backend configuration:
   ```bash
   cp backend/.env.example backend/.env
   # Open backend/.env and update API keys/tokens
   ```
3. Run Docker Compose:
   ```bash
   docker-compose up -d --build
   ```
4. Access the applications:
   - **Frontend Dashboard**: `http://localhost:3000`
   - **FastAPI API Server**: `http://localhost:8000`
   - **Interactive API Documentation**: `http://localhost:8000/docs`

---

### Method 2: Manual Development Setup

#### 1. Start Support Services
Ensure a local **PostgreSQL** instance and a **Redis** instance are running.

#### 2. Run the Backend API
```bash
cd backend
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Edit .env with your local credentials and API keys

uvicorn app.main:app --reload --port 8000
```

#### 3. Run the Frontend Dashboard
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` in your web browser.

---

## 🤖 AI Agent Breakdown

| Agent | Script | Core Function | Inputs | Outputs |
|---|---|---|---|---|
| **News Analyst** | [news_analyst.py](file:///d:/StockMarket_AI/backend/app/agents/news_analyst.py) | Scrapes and monitors financial news articles. | Symbol names | List of categorized articles with source |
| **Sentiment Agent** | [sentiment_agent.py](file:///d:/StockMarket_AI/backend/app/agents/sentiment_agent.py) | Computes sentiment index scores. | News articles list | Combined sentiment polarity and confidence level |
| **Technical Analyst** | [technical_analyst.py](file:///d:/StockMarket_AI/backend/app/agents/technical_analyst.py) | Inspects chart patterns and indicators. | Market price history | Chart bias, key support/resistance levels |
| **Strategy Agent** | [strategy_agent.py](file:///d:/StockMarket_AI/backend/app/agents/strategy_agent.py) | Matches market patterns to specific trading tactics. | Combined tech + news + OI sentiment | Precise trade signal target options |
| **Risk Manager** | [risk_manager.py](file:///d:/StockMarket_AI/backend/app/agents/risk_manager.py) | Verifies trade limits and portfolio drawdown. | Generated signal, open trades | Boolean Approval status and target quantities |
| **Execution Agent** | [execution_agent.py](file:///d:/StockMarket_AI/backend/app/agents/execution_agent.py) | Places orders and manages order state. | Signal + Risk approval | Executed order payload / validation receipt |

---

## 🔌 API & WebSocket Reference

### Rest Endpoints

- **`GET /api/health`**: Service diagnostic health check.
- **`GET /api/option-chain/{symbol}?expiry=YYYY-MM-DD`**: Returns calculated option chain matrix (greeks, strikes, volumes).
- **`GET /api/signals`**: Gets the latest generated trade signals and pipeline status.
- **`POST /api/pipeline/run`**: Manually triggers the full analysis and decision pipeline.
- **`GET /api/positions`**: Fetches active positions and computes floating PnL.
- **`POST /api/orders/confirm`**: Commits a pending trade signal to the market (Human-in-the-Loop approval).
- **`POST /api/positions/exit?symbol={symbol}`**: Immediately exits a position with a market order.
- **`GET /api/analytics/summary`**: Returns total profit factors, Sharpe ratio, win rate, and performance curve metrics.

### WebSocket Interface

Establish a connection to `ws://localhost:8000/ws` for reactive frontend actions:
- **Incoming Messages**:
  - `{"command": "ping"}`: Heartbeat check.
  - `{"command": "subscribe", "channel": "agent_signals"}`: Stream live pipeline phase transitions.
  - `{"command": "run_pipeline", "symbol": "NIFTY"}`: Trigger orchestrator calculation in the background.
  - `{"command": "confirm_trade", "signal": {...}}`: Submit manual confirmation payload.
- **Broadcast Events**:
  - `phase_start` / `phase_complete`: Emitted as agents transition between pipeline execution steps.
  - `new_signal`: Emitted when the Strategy Agent discovers a new opportunity.
  - `trade_executed`: Dispatched on successful broker execution.

---

## ⚠️ Disclaimer & Risk Warning

This software is developed strictly for **educational and research purposes**. Financial markets, especially options trading, involve high leverage and significant capital risks. 

- This system is set to **Paper Trading** by default. Use live configurations at your own discretion.
- The authors and contributors are not registered financial advisors and bear no liability for capital losses incurred using this software.
- Trading algorithms deployed in Indian markets must comply with guidelines set forth by **SEBI (Securities and Exchange Board of India)**.
