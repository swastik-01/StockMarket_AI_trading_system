"use client";

import { useState } from "react";

export default function Portfolio({ positions, trades, analytics, onExitPosition, loading }) {
  const [exitReason, setExitReason] = useState("Target reached");
  const [showExitModal, setShowExitModal] = useState(null);

  if (loading) {
    return (
      <div style={{ textAlign: "center", padding: "var(--space-12)", color: "var(--text-muted)" }}>
        <div className="skeleton" style={{ width: 150, height: 30, margin: "0 auto var(--space-4)" }} />
        <div className="skeleton" style={{ width: "100%", height: 200 }} />
      </div>
    );
  }

  // Calculate metrics
  const cash = analytics?.capital || 100000.0;
  const realizedPnL = analytics?.net_pnl || 0.0;
  const openPnL = positions ? positions.reduce((acc, pos) => acc + (pos.pnl || 0), 0) : 0.0;
  const netAssetValue = cash + openPnL;

  const handleExitClick = (pos) => {
    setShowExitModal(pos);
  };

  const handleConfirmExit = () => {
    if (showExitModal) {
      onExitPosition(showExitModal.symbol, exitReason);
      setShowExitModal(null);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-6)" }}>
      {/* Account Overview Cards */}
      <div className="dashboard-grid overview">
        <div className="stat-card">
          <div className="stat-label">
            <span>💼</span> Net Asset Value
          </div>
          <div className="stat-value" style={{ color: "var(--text-bright)" }}>
            ₹{netAssetValue.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
          </div>
          <div className="stat-change neutral">
            Cash + Open P&L
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-label">
            <span>💵</span> Capital Cash Balance
          </div>
          <div className="stat-value" style={{ color: "var(--text-bright)" }}>
            ₹{cash.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
          </div>
          <div className="stat-change neutral">
            Available margin
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-label">
            <span>📊</span> Open Positions P&L
          </div>
          <div className={`stat-value ${openPnL >= 0 ? "profit" : "loss"}`}>
            {openPnL >= 0 ? "+" : ""}₹{openPnL.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
          </div>
          <div className={`stat-change ${openPnL >= 0 ? "positive" : "negative"}`}>
            {openPnL >= 0 ? "🟢" : "🔴"} Unrealized
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-label">
            <span>📈</span> Realized P&L
          </div>
          <div className={`stat-value ${realizedPnL >= 0 ? "profit" : "loss"}`}>
            {realizedPnL >= 0 ? "+" : ""}₹{realizedPnL.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
          </div>
          <div className={`stat-change ${realizedPnL >= 0 ? "positive" : "negative"}`}>
            Cumulative Closed
          </div>
        </div>
      </div>

      {/* Open Positions */}
      <div className="card animate-fade-in">
        <div className="card-header">
          <h2 className="card-title">
            <span className="icon">⚡</span> Active Options Positions
          </h2>
          <span className="card-badge live">LIVE</span>
        </div>

        {!positions || positions.length === 0 ? (
          <div style={{ textAlign: "center", padding: "var(--space-6)", color: "var(--text-muted)" }}>
            No active positions. Run AI analysis to find entry signals.
          </div>
        ) : (
          <div className="option-chain-wrapper">
            <table className="option-chain-table" style={{ width: "100%", fontFamily: "var(--font-sans)" }}>
              <thead>
                <tr>
                  <th style={{ textAlign: "left" }}>Symbol</th>
                  <th style={{ textAlign: "right" }}>Type</th>
                  <th style={{ textAlign: "right" }}>Strike</th>
                  <th style={{ textAlign: "right" }}>Qty</th>
                  <th style={{ textAlign: "right" }}>Avg Price</th>
                  <th style={{ textAlign: "right" }}>LTP</th>
                  <th style={{ textAlign: "right" }}>Unrealized P&L</th>
                  <th style={{ textAlign: "center" }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {positions.map((pos, idx) => {
                  const isProfit = pos.pnl >= 0;
                  return (
                    <tr key={idx} style={{ verticalAlign: "middle" }}>
                      <td style={{ textAlign: "left", fontWeight: "600", color: "var(--text-bright)" }}>
                        {pos.symbol}
                      </td>
                      <td style={{ textAlign: "right" }}>
                        <span className={`sentiment-badge ${pos.option_type === "CE" ? "bullish" : "bearish"}`} style={{ padding: "2px 8px" }}>
                          {pos.option_type || "CE"}
                        </span>
                      </td>
                      <td style={{ textAlign: "right", fontFamily: "var(--font-mono)" }}>
                        {pos.strike_price || "-"}
                      </td>
                      <td style={{ textAlign: "right", fontFamily: "var(--font-mono)" }}>
                        {pos.quantity}
                      </td>
                      <td style={{ textAlign: "right", fontFamily: "var(--font-mono)" }}>
                        ₹{pos.avg_price?.toFixed(2)}
                      </td>
                      <td style={{ textAlign: "right", fontFamily: "var(--font-mono)" }}>
                        ₹{pos.current_price?.toFixed(2)}
                      </td>
                      <td className={isProfit ? "oi-positive" : "oi-negative"} style={{ textAlign: "right", fontWeight: "600", fontFamily: "var(--font-mono)" }}>
                        {isProfit ? "+" : ""}₹{pos.pnl?.toFixed(2)} ({pos.pnl_pct?.toFixed(2)}%)
                      </td>
                      <td style={{ textAlign: "center" }}>
                        <button
                          className="btn"
                          style={{
                            padding: "var(--space-1) var(--space-3)",
                            fontSize: "var(--text-xs)",
                            backgroundColor: "rgba(239, 68, 68, 0.15)",
                            color: "var(--loss)",
                            border: "1px solid rgba(239, 68, 68, 0.3)",
                            borderRadius: "var(--radius-sm)",
                            cursor: "pointer",
                          }}
                          onClick={() => handleExitClick(pos)}
                        >
                          Exit Pos
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Trade History */}
      <div className="card animate-fade-in">
        <div className="card-header">
          <h2 className="card-title">
            <span className="icon">📜</span> Executed Trades Log
          </h2>
          <span className="card-badge" style={{ backgroundColor: "rgba(255,255,255,0.05)", color: "var(--text-secondary)" }}>
            {trades?.length || 0} Total
          </span>
        </div>

        {!trades || trades.length === 0 ? (
          <div style={{ textAlign: "center", padding: "var(--space-6)", color: "var(--text-muted)" }}>
            No trade history available yet.
          </div>
        ) : (
          <div className="option-chain-wrapper">
            <table className="option-chain-table" style={{ width: "100%", fontFamily: "var(--font-sans)" }}>
              <thead>
                <tr>
                  <th style={{ textAlign: "left" }}>ID</th>
                  <th style={{ textAlign: "left" }}>Symbol</th>
                  <th style={{ textAlign: "right" }}>Type</th>
                  <th style={{ textAlign: "right" }}>Qty</th>
                  <th style={{ textAlign: "right" }}>Entry Price</th>
                  <th style={{ textAlign: "right" }}>Exit Price</th>
                  <th style={{ textAlign: "right" }}>Realized P&L</th>
                  <th style={{ textAlign: "left" }}>Strategy</th>
                  <th style={{ textAlign: "right" }}>Date</th>
                </tr>
              </thead>
              <tbody>
                {trades.map((trade) => {
                  const isProfit = trade.pnl >= 0;
                  const dateStr = trade.entry_time
                    ? new Date(trade.entry_time).toLocaleDateString("en-IN", { day: "2-digit", month: "short" })
                    : "-";
                  return (
                    <tr key={trade.id}>
                      <td style={{ textAlign: "left", color: "var(--text-muted)", fontFamily: "var(--font-mono)" }}>
                        #{trade.id}
                      </td>
                      <td style={{ textAlign: "left", fontWeight: "600", color: "var(--text-bright)" }}>
                        {trade.symbol}
                      </td>
                      <td style={{ textAlign: "right" }}>
                        <span className={`sentiment-badge ${trade.option_type === "CE" ? "bullish" : "bearish"}`}>
                          {trade.option_type || "CE"}
                        </span>
                      </td>
                      <td style={{ textAlign: "right", fontFamily: "var(--font-mono)" }}>
                        {trade.quantity}
                      </td>
                      <td style={{ textAlign: "right", fontFamily: "var(--font-mono)" }}>
                        ₹{trade.entry_price?.toFixed(2)}
                      </td>
                      <td style={{ textAlign: "right", fontFamily: "var(--font-mono)" }}>
                        {trade.exit_price ? `₹${trade.exit_price.toFixed(2)}` : "Open"}
                      </td>
                      <td className={trade.exit_price ? (isProfit ? "oi-positive" : "oi-negative") : ""} style={{ textAlign: "right", fontWeight: "600", fontFamily: "var(--font-mono)" }}>
                        {trade.exit_price ? `${isProfit ? "+" : ""}₹${trade.pnl?.toFixed(2)}` : "Open"}
                      </td>
                      <td style={{ textAlign: "left", fontSize: "var(--text-xs)", color: "var(--text-secondary)" }}>
                        {trade.strategy_name?.replace(/_/g, " ")}
                      </td>
                      <td style={{ textAlign: "right", fontSize: "var(--text-xs)", color: "var(--text-muted)" }}>
                        {dateStr}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Exit Modal confirmation */}
      {showExitModal && (
        <div style={{
          position: "fixed",
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          backgroundColor: "rgba(0,0,0,0.6)",
          backdropFilter: "blur(5px)",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          zIndex: 1000,
        }}>
          <div className="card" style={{ width: "420px", background: "var(--bg-elevated)", border: "1px solid var(--border-active)" }}>
            <h3 style={{ fontSize: "var(--text-lg)", fontWeight: "600", marginBottom: "var(--space-4)" }}>Confirm Position Exit</h3>
            <p style={{ fontSize: "var(--text-sm)", color: "var(--text-secondary)", marginBottom: "var(--space-4)" }}>
              Are you sure you want to exit your position in <strong style={{ color: "var(--text-bright)" }}>{showExitModal.symbol}</strong>? This will execute a market order to close the position.
            </p>
            
            <div style={{ marginBottom: "var(--space-5)" }}>
              <label style={{ fontSize: "var(--text-xs)", color: "var(--text-muted)", display: "block", marginBottom: "var(--space-2)" }}>Exit Reason</label>
              <select
                value={exitReason}
                onChange={(e) => setExitReason(e.target.value)}
                style={{
                  width: "100%",
                  padding: "var(--space-2) var(--space-3)",
                  backgroundColor: "var(--bg-input)",
                  border: "1px solid var(--border-primary)",
                  borderRadius: "var(--radius-sm)",
                  color: "var(--text-primary)",
                }}
              >
                <option value="Target reached">Target reached</option>
                <option value="Stop Loss triggered">Stop Loss triggered</option>
                <option value="Manual override">Manual override</option>
                <option value="Market reversal signal">Market reversal signal</option>
                <option value="Time limit expired">Time limit expired</option>
              </select>
            </div>

            <div style={{ display: "flex", justifyContent: "flex-end", gap: "var(--space-3)" }}>
              <button
                className="btn"
                style={{
                  padding: "var(--space-2) var(--space-4)",
                  backgroundColor: "transparent",
                  color: "var(--text-secondary)",
                  border: "1px solid var(--border-primary)",
                }}
                onClick={() => setShowExitModal(null)}
              >
                Cancel
              </button>
              <button
                className="btn"
                style={{
                  padding: "var(--space-2) var(--space-4)",
                  backgroundColor: "var(--loss)",
                  color: "white",
                  border: "none",
                  boxShadow: "0 0 15px rgba(239, 68, 68, 0.4)",
                }}
                onClick={handleConfirmExit}
              >
                Confirm Exit
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
