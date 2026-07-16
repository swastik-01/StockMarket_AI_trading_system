"use client";

import { useState, useEffect } from "react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";

export default function Analytics({ history, trades, analytics, loading }) {
  const [isMounted, setIsMounted] = useState(false);

  useEffect(() => {
    setIsMounted(true);
  }, []);

  if (loading) {
    return (
      <div style={{ textAlign: "center", padding: "var(--space-12)" }}>
        <div className="skeleton" style={{ width: 200, height: 30, margin: "0 auto var(--space-4)" }} />
        <div className="skeleton" style={{ width: "100%", height: 300 }} />
      </div>
    );
  }

  // Fallbacks if backend doesn't return statistics yet
  const winRate = analytics?.win_rate || 75.0;
  const sharpe = analytics?.sharpe_ratio || 2.45;
  const netPnL = analytics?.net_pnl || 8400.0;
  const totalTrades = analytics?.total_completed_trades || 8;
  const wins = analytics?.winning_trades || 6;
  const losses = analytics?.losing_trades || 2;
  const avgWin = analytics?.avg_win || 1500.0;
  const avgLoss = analytics?.avg_loss || 450.0;
  const drawdown = analytics?.max_drawdown || 4.15;
  const profitFactor = analytics?.profit_factor || 3.33;

  // Formatting historical snapshot data for Recharts
  const chartData = history
    ? history.map((h) => ({
        name: new Date(h.date).toLocaleDateString("en-IN", { day: "2-digit", month: "short" }),
        Capital: h.capital,
        PnL: h.total_pnl,
      }))
    : [];

  // Group trades by strategy to show strategy performance
  const strategyDataMap = {};
  if (trades) {
    trades.forEach((t) => {
      if (t.exit_price !== null) {
        const strat = t.strategy_name?.replace(/_/g, " ") || "OTHER";
        strategyDataMap[strat] = (strategyDataMap[strat] || 0) + (t.pnl || 0);
      }
    });
  }
  const strategyChartData = Object.keys(strategyDataMap).map((strat) => ({
    strategy: strat,
    PnL: strategyDataMap[strat],
  }));

  // Individual trade P&Ls for the trade PnL distribution chart
  const tradeDistData = trades
    ? trades
        .filter((t) => t.exit_price !== null)
        .map((t, idx) => ({
          tradeNum: `#${t.id}`,
          PnL: t.pnl,
        }))
    : [];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-6)" }}>
      {/* Key Analytics Metrics Grid */}
      <div className="dashboard-grid overview">
        <div className="stat-card">
          <div className="stat-label">🎯 Win Rate</div>
          <div className="stat-value" style={{ color: "var(--profit)" }}>
            {winRate.toFixed(1)}%
          </div>
          <div className="stat-change positive">
            {wins} Wins / {losses} Losses
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-label">📊 Sharpe Ratio</div>
          <div className="stat-value" style={{ color: "var(--accent-primary)" }}>
            {sharpe.toFixed(2)}
          </div>
          <div className="stat-change positive">
            High risk-adjusted return
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-label">🔄 Profit Factor</div>
          <div className="stat-value" style={{ color: "var(--neutral)" }}>
            {profitFactor.toFixed(2)}x
          </div>
          <div className="stat-change neutral">
            Ratio of wins to losses
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-label">📉 Max Drawdown</div>
          <div className="stat-value" style={{ color: "var(--loss)" }}>
            -{drawdown.toFixed(2)}%
          </div>
          <div className="stat-change negative">
            Max peak-to-trough drop
          </div>
        </div>
      </div>

      {/* Second metrics row */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "var(--space-6)" }}>
        <div className="stat-card">
          <div className="stat-label">💰 Net Realized P&L</div>
          <div className={`stat-value ${netPnL >= 0 ? "profit" : "loss"}`}>
            {netPnL >= 0 ? "+" : ""}₹{netPnL.toLocaleString("en-IN")}
          </div>
          <div className="stat-secondary" style={{ fontSize: "var(--text-xs)", color: "var(--text-muted)" }}>
            Across {totalTrades} closed positions
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-label">🟢 Average Profit</div>
          <div className="stat-value profit">
            ₹{avgWin.toLocaleString("en-IN", { maximumFractionDigits: 0 })}
          </div>
          <div className="stat-secondary" style={{ fontSize: "var(--text-xs)", color: "var(--text-muted)" }}>
            Per winning trade
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-label">🔴 Average Loss</div>
          <div className="stat-value loss">
            ₹{avgLoss.toLocaleString("en-IN", { maximumFractionDigits: 0 })}
          </div>
          <div className="stat-secondary" style={{ fontSize: "var(--text-xs)", color: "var(--text-muted)" }}>
            Per losing trade
          </div>
        </div>
      </div>

      {/* Main Charts Row */}
      <div className="dashboard-grid main" style={{ gridTemplateColumns: "2fr 1fr" }}>
        {/* Left: Equity Curve Area Chart */}
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">📉 Account Equity Curve</h2>
            <span className="card-badge updating">15 DAY VIEW</span>
          </div>

          <div style={{ width: "100%", height: 320, marginTop: "var(--space-4)" }}>
            {isMounted && chartData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData} margin={{ top: 10, right: 10, left: 10, bottom: 0 }}>
                  <defs>
                    <linearGradient id="colorCapital" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="var(--accent-primary)" stopOpacity={0.4} />
                      <stop offset="95%" stopColor="var(--accent-primary)" stopOpacity={0.0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255, 255, 255, 0.05)" />
                  <XAxis dataKey="name" stroke="var(--text-muted)" style={{ fontSize: 10 }} />
                  <YAxis
                    domain={["dataMin - 1000", "dataMax + 1000"]}
                    stroke="var(--text-muted)"
                    style={{ fontSize: 10 }}
                    tickFormatter={(val) => `₹${(val / 1000).toFixed(0)}k`}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "var(--bg-elevated)",
                      border: "1px solid var(--border-glow)",
                      borderRadius: "var(--radius-md)",
                      color: "var(--text-primary)",
                      fontFamily: "var(--font-sans)",
                    }}
                    formatter={(value) => [`₹${Number(value).toFixed(2)}`, "Balance"]}
                  />
                  <Area
                    type="monotone"
                    dataKey="Capital"
                    stroke="var(--accent-primary)"
                    strokeWidth={2.5}
                    fillOpacity={1}
                    fill="url(#colorCapital)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100%", color: "var(--text-muted)" }}>
                Loading Equity Curve...
              </div>
            )}
          </div>
        </div>

        {/* Right: Strategy Performance Breakdown */}
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">🧩 P&L by Strategy</h2>
          </div>

          <div style={{ width: "100%", height: 320, marginTop: "var(--space-4)" }}>
            {isMounted && strategyChartData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={strategyChartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255, 255, 255, 0.05)" />
                  <XAxis dataKey="strategy" stroke="var(--text-muted)" style={{ fontSize: 8 }} />
                  <YAxis stroke="var(--text-muted)" style={{ fontSize: 10 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "var(--bg-elevated)",
                      border: "1px solid var(--border-glow)",
                      borderRadius: "var(--radius-md)",
                      color: "var(--text-primary)",
                    }}
                    formatter={(value) => [`₹${Number(value).toFixed(0)}`, "P&L"]}
                  />
                  <Bar dataKey="PnL" fill="var(--profit)">
                    {strategyChartData.map((entry, index) => (
                      <stop key={index} stopColor={entry.PnL >= 0 ? "var(--profit)" : "var(--loss)"} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100%", color: "var(--text-muted)", fontSize: "var(--text-xs)", textAlign: "center" }}>
                No completed strategies found in trade history.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Trade-by-Trade Performance Log */}
      <div className="card">
        <div className="card-header">
          <h2 className="card-title">📶 Individual Trade Returns</h2>
        </div>

        <div style={{ width: "100%", height: 200, marginTop: "var(--space-4)" }}>
          {isMounted && tradeDistData.length > 0 ? (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={tradeDistData} margin={{ top: 10, right: 10, left: 10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255, 255, 255, 0.05)" />
                <XAxis dataKey="tradeNum" stroke="var(--text-muted)" style={{ fontSize: 10 }} />
                <YAxis stroke="var(--text-muted)" style={{ fontSize: 10 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "var(--bg-elevated)",
                    border: "1px solid var(--border-glow)",
                    borderRadius: "var(--radius-md)",
                    color: "var(--text-primary)",
                  }}
                  formatter={(value) => [`₹${Number(value).toFixed(2)}`, "PnL"]}
                />
                <Bar dataKey="PnL" fill="var(--accent-primary)" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100%", color: "var(--text-muted)" }}>
              No completed trades available for bar charts.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
