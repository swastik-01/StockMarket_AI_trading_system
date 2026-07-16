"use client";

import { useState, useEffect, useCallback } from "react";
import Sidebar from "../components/Sidebar";
import MarketOverview from "../components/MarketOverview";
import SignalCards from "../components/SignalCards";
import OptionChainPanel from "../components/OptionChainPanel";
import NewsFeed from "../components/NewsFeed";
import AgentStatus from "../components/AgentStatus";
import ActivityFeed from "../components/ActivityFeed";
import Portfolio from "../components/Portfolio";
import Analytics from "../components/Analytics";

const API_BASE = "http://localhost:8000";

export default function Dashboard() {
  const [marketData, setMarketData] = useState(null);
  const [signals, setSignals] = useState([]);
  const [optionChain, setOptionChain] = useState(null);
  const [news, setNews] = useState([]);
  const [agents, setAgents] = useState([]);
  const [pipelineState, setPipelineState] = useState(null);
  const [activities, setActivities] = useState([]);
  const [loading, setLoading] = useState(true);
  const [wsConnected, setWsConnected] = useState(false);
  const [activeSection, setActiveSection] = useState("dashboard");
  const [positions, setPositions] = useState([]);
  const [trades, setTrades] = useState([]);
  const [portfolioHistory, setPortfolioHistory] = useState([]);
  const [analyticsSummary, setAnalyticsSummary] = useState(null);

  // Fetch initial data
  useEffect(() => {
    fetchAllData();
    const interval = setInterval(fetchAllData, 30000); // Refresh every 30s
    return () => clearInterval(interval);
  }, []);

  // WebSocket connection
  useEffect(() => {
    let ws;
    let reconnectTimeout;

    function connectWS() {
      try {
        ws = new WebSocket("ws://localhost:8000/ws");

        ws.onopen = () => {
          setWsConnected(true);
          ws.send(JSON.stringify({ command: "subscribe", channel: "all" }));
          addActivity("system", "🔌 Connected to AI backend");
        };

        ws.onmessage = (event) => {
          try {
            const msg = JSON.parse(event.data);
            handleWSMessage(msg);
          } catch (e) {
            console.error("WS parse error:", e);
          }
        };

        ws.onclose = () => {
          setWsConnected(false);
          reconnectTimeout = setTimeout(connectWS, 3000);
        };

        ws.onerror = () => {
          setWsConnected(false);
        };
      } catch (e) {
        console.error("WS connection error:", e);
        reconnectTimeout = setTimeout(connectWS, 5000);
      }
    }

    connectWS();

    return () => {
      if (ws) ws.close();
      if (reconnectTimeout) clearTimeout(reconnectTimeout);
    };
  }, []);

  const handleWSMessage = useCallback((msg) => {
    const { event, data } = msg;

    switch (event) {
      case "phase_start":
        addActivity("research", `🔄 Phase started: ${data.phase}`);
        break;
      case "phase_complete":
        addActivity("signal", `✅ Phase complete: ${data.phase}`);
        break;
      case "new_signal":
        if (data.signal) {
          setSignals((prev) => [data.signal, ...prev]);
          addActivity("signal", `🎯 New signal: ${data.signal.action} ${data.signal.symbol} ${data.signal.option_type} ${data.signal.strike_price}`);
        }
        break;
      case "trade_executed":
        addActivity("trade", `⚡ Trade executed: ${data.side} ${data.symbol} @ ₹${data.price}`);
        break;
      case "pipeline_complete":
        fetchAllData();
        addActivity("system", `🏁 Pipeline complete: ${data.outcome}`);
        break;
      case "confirmation_needed":
        addActivity("risk", `⚠️ Trade needs confirmation: ₹${data.order_value}`);
        break;
    }
  }, []);

  function addActivity(type, text) {
    setActivities((prev) => [
      { type, text, time: new Date().toLocaleTimeString("en-IN") },
      ...prev.slice(0, 49),
    ]);
  }

  async function fetchAllData() {
    try {
      const [marketRes, signalsRes, agentsRes, newsRes, positionsRes, tradesRes, historyRes, analyticsRes] = await Promise.allSettled([
        fetch(`${API_BASE}/api/market/overview`).then((r) => r.json()),
        fetch(`${API_BASE}/api/signals`).then((r) => r.json()),
        fetch(`${API_BASE}/api/agents`).then((r) => r.json()),
        fetch(`${API_BASE}/api/news`).then((r) => r.json()),
        fetch(`${API_BASE}/api/positions`).then((r) => r.json()),
        fetch(`${API_BASE}/api/trades`).then((r) => r.json()),
        fetch(`${API_BASE}/api/portfolio/history`).then((r) => r.json()),
        fetch(`${API_BASE}/api/analytics/summary`).then((r) => r.json()),
      ]);

      if (marketRes.status === "fulfilled") setMarketData(marketRes.value);
      if (signalsRes.status === "fulfilled") {
        setSignals(signalsRes.value.signals || []);
        setPipelineState(signalsRes.value.pipeline_state);
      }
      if (agentsRes.status === "fulfilled") setAgents(agentsRes.value.agents || []);
      if (newsRes.status === "fulfilled") setNews(newsRes.value.news_items || []);
      if (positionsRes.status === "fulfilled") setPositions(positionsRes.value.positions || []);
      if (tradesRes.status === "fulfilled") setTrades(tradesRes.value.trades || []);
      if (historyRes.status === "fulfilled") setPortfolioHistory(historyRes.value.history || []);
      if (analyticsRes.status === "fulfilled") setAnalyticsSummary(analyticsRes.value);
    } catch (e) {
      console.error("Fetch error:", e);
    } finally {
      setLoading(false);
    }
  }

  async function fetchOptionChain(symbol = "NIFTY") {
    try {
      const res = await fetch(`${API_BASE}/api/option-chain/${symbol}`);
      const data = await res.json();
      setOptionChain(data);
    } catch (e) {
      console.error("Option chain fetch error:", e);
    }
  }

  async function runPipeline(symbol = "NIFTY") {
    addActivity("research", `🚀 Starting AI pipeline for ${symbol}...`);
    try {
      const res = await fetch(`${API_BASE}/api/pipeline/run?symbol=${symbol}`, {
        method: "POST",
      });
      const data = await res.json();
      addActivity("signal", `🏁 Pipeline result: ${data.outcome}`);
      fetchAllData();
    } catch (e) {
      addActivity("system", `❌ Pipeline error: ${e.message}`);
    }
  }

  async function confirmTrade(signal) {
    try {
      const res = await fetch(`${API_BASE}/api/orders/confirm`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(signal),
      });
      const data = await res.json();
      addActivity("trade", `✅ Trade confirmed: ${data.status}`);
      fetchAllData();
    } catch (e) {
      addActivity("trade", `❌ Confirm error: ${e.message}`);
    }
  }

  async function handleExitPosition(symbol, reason) {
    addActivity("trade", `Exiting position in ${symbol}...`);
    try {
      const res = await fetch(`${API_BASE}/api/positions/exit?symbol=${symbol}&reason=${encodeURIComponent(reason)}`, {
        method: "POST"
      });
      const data = await res.json();
      if (data.status === "EXECUTED") {
        addActivity("trade", `✅ Successfully exited ${symbol}. P&L: ₹${data.pnl}`);
      } else {
        addActivity("trade", `❌ Exit failed: ${data.message || "Unknown error"}`);
      }
      fetchAllData();
    } catch (e) {
      addActivity("trade", `❌ Exit error: ${e.message}`);
    }
  }

  return (
    <div className="layout">
      <Sidebar
        activeSection={activeSection}
        onNavigate={setActiveSection}
        wsConnected={wsConnected}
      />

      <main className="main-content">
        {activeSection === "dashboard" && (
          <>
            {/* Page Header */}
            <div className="page-header">
              <div>
                <h1 className="page-title">Dashboard</h1>
                <p className="page-subtitle">
                  Multi-Agent AI Trading System •{" "}
                  {marketData?.market_status === "OPEN"
                    ? "🟢 Market Open"
                    : "🔴 Market Closed"}
                </p>
              </div>
              <div style={{ display: "flex", gap: "var(--space-3)" }}>
                <button className="btn btn-secondary" onClick={() => fetchOptionChain()}>
                  📊 Load Chain
                </button>
                <button className="btn btn-primary" onClick={() => runPipeline()}>
                  🤖 Run AI Analysis
                </button>
              </div>
            </div>

            {/* Market Overview Stats */}
            <div className="dashboard-grid overview" style={{ marginBottom: "var(--space-6)" }}>
              <MarketOverview data={marketData} loading={loading} />
            </div>

            {/* Main Content Grid */}
            <div className="dashboard-grid main" style={{ marginBottom: "var(--space-6)" }}>
              {/* Left: Signals + Option Chain */}
              <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-6)" }}>
                {/* AI Signals */}
                <div className="card">
                  <div className="card-header">
                    <h2 className="card-title">
                      <span className="icon">🎯</span> AI Trade Signals
                    </h2>
                    <span className="card-badge updating">LIVE</span>
                  </div>
                  <SignalCards signals={signals} onConfirm={confirmTrade} />
                </div>

                {/* Option Chain Preview */}
                {optionChain && (
                  <div className="card">
                    <div className="card-header">
                      <h2 className="card-title">
                        <span className="icon">📊</span> Option Chain
                      </h2>
                    </div>
                    <OptionChainPanel data={optionChain} />
                  </div>
                )}
              </div>

              {/* Right: Activity + News + Agents */}
              <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-6)" }}>
                {/* Activity Feed */}
                <div className="card">
                  <div className="card-header">
                    <h2 className="card-title">
                      <span className="icon">⚡</span> Activity
                    </h2>
                  </div>
                  <ActivityFeed activities={activities} />
                </div>

                {/* Agent Status */}
                <div className="card">
                  <div className="card-header">
                    <h2 className="card-title">
                      <span className="icon">🤖</span> Agent Status
                    </h2>
                  </div>
                  <AgentStatus agents={agents} />
                </div>

                {/* News Feed */}
                <div className="card">
                  <div className="card-header">
                    <h2 className="card-title">
                      <span className="icon">📰</span> Market News
                    </h2>
                  </div>
                  <NewsFeed items={news} />
                </div>
              </div>
            </div>
          </>
        )}

        {activeSection === "option-chain" && (
          <>
            <div className="page-header">
              <div>
                <h1 className="page-title">Option Chain Analysis</h1>
                <p className="page-subtitle">Real-time option chain with Greeks, OI, and IV analysis</p>
              </div>
              <div style={{ display: "flex", gap: "var(--space-3)" }}>
                <button className="btn btn-primary" onClick={() => fetchOptionChain("NIFTY")}>
                  NIFTY
                </button>
                <button className="btn btn-secondary" onClick={() => fetchOptionChain("BANKNIFTY")}>
                  BANKNIFTY
                </button>
              </div>
            </div>
            <div className="card">
              <OptionChainPanel data={optionChain} expanded />
            </div>
          </>
        )}

        {activeSection === "signals" && (
          <>
            <div className="page-header">
              <div>
                <h1 className="page-title">Trade Signals</h1>
                <p className="page-subtitle">AI-generated recommendations with entry/exit timing</p>
              </div>
              <button className="btn btn-primary" onClick={() => runPipeline()}>
                🤖 Generate New Signal
              </button>
            </div>
            <div className="dashboard-grid signals">
              <SignalCards signals={signals} onConfirm={confirmTrade} expanded />
            </div>
          </>
        )}

        {activeSection === "news" && (
          <>
            <div className="page-header">
              <div>
                <h1 className="page-title">News & Sentiment</h1>
                <p className="page-subtitle">Real-time financial news with AI sentiment analysis</p>
              </div>
            </div>
            <div className="card">
              <NewsFeed items={news} expanded />
            </div>
          </>
        )}

        {activeSection === "agents" && (
          <>
            <div className="page-header">
              <div>
                <h1 className="page-title">Agent Control Center</h1>
                <p className="page-subtitle">Monitor and manage all AI agents</p>
              </div>
            </div>
            <div className="agent-grid">
              <AgentStatus agents={agents} expanded />
            </div>
          </>
        )}

        {activeSection === "portfolio" && (
          <>
            <div className="page-header">
              <div>
                <h1 className="page-title">Portfolio Manager</h1>
                <p className="page-subtitle">Manage open positions and view completed trade logs</p>
              </div>
              <button className="btn btn-secondary" onClick={() => fetchAllData()}>
                🔄 Refresh
              </button>
            </div>
            <Portfolio
              positions={positions}
              trades={trades}
              analytics={analyticsSummary}
              onExitPosition={handleExitPosition}
              loading={loading}
            />
          </>
        )}

        {activeSection === "analytics" && (
          <>
            <div className="page-header">
              <div>
                <h1 className="page-title">AI Performance Analytics</h1>
                <p className="page-subtitle">Track equity curve growth, hit rates, and strategy efficiency</p>
              </div>
              <button className="btn btn-secondary" onClick={() => fetchAllData()}>
                🔄 Refresh
              </button>
            </div>
            <Analytics
              history={portfolioHistory}
              trades={trades}
              analytics={analyticsSummary}
              loading={loading}
            />
          </>
        )}
      </main>
    </div>
  );
}
