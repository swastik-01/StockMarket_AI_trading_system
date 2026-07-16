"use client";

export default function SignalCards({ signals, onConfirm, expanded }) {
  if (!signals || signals.length === 0) {
    return (
      <div style={{
        textAlign: "center",
        padding: "var(--space-10)",
        color: "var(--text-muted)",
      }}>
        <div style={{ fontSize: "3rem", marginBottom: "var(--space-4)" }}>🎯</div>
        <p style={{ fontSize: "var(--text-sm)" }}>No signals yet. Click &quot;Run AI Analysis&quot; to generate trade recommendations.</p>
      </div>
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-4)" }}>
      {signals.map((signal, i) => (
        <SignalCard key={i} signal={signal} onConfirm={onConfirm} />
      ))}
    </div>
  );
}

function SignalCard({ signal, onConfirm }) {
  if (!signal) return null;

  const isBuy = signal.action === "BUY";
  const confidence = (signal.confidence || 0) * 100;

  return (
    <div className={`signal-card ${isBuy ? "buy" : "sell"} animate-slide-in`}>
      {/* Header */}
      <div className="signal-header">
        <div>
          <div className="signal-instrument">
            {signal.symbol} {signal.strike_price} {signal.option_type}
          </div>
          <div style={{ fontSize: "var(--text-xs)", color: "var(--text-muted)", marginTop: 4 }}>
            {signal.strategy_name} • {signal.expiry_date}
          </div>
        </div>
        <span className={`signal-action-badge ${isBuy ? "buy" : "sell"}`}>
          {signal.action}
        </span>
      </div>

      {/* Price Grid */}
      <div className="signal-prices">
        <div className="price-item">
          <div className="price-label">Entry Range</div>
          <div className="price-value entry">
            ₹{signal.entry_price_min?.toFixed(1)} - ₹{signal.entry_price_max?.toFixed(1)}
          </div>
        </div>
        <div className="price-item">
          <div className="price-label">Target</div>
          <div className="price-value target">₹{signal.target_price?.toFixed(1)}</div>
        </div>
        <div className="price-item">
          <div className="price-label">Stop Loss</div>
          <div className="price-value sl">₹{signal.stop_loss?.toFixed(1)}</div>
        </div>
      </div>

      {/* Confidence Bar */}
      <div className="signal-confidence">
        <div style={{
          display: "flex",
          justifyContent: "space-between",
          marginBottom: "var(--space-2)",
          fontSize: "var(--text-xs)",
          color: "var(--text-muted)",
        }}>
          <span>Confidence</span>
          <span style={{ color: confidence >= 70 ? "var(--profit)" : "var(--neutral)", fontWeight: 600 }}>
            {confidence.toFixed(1)}%
          </span>
        </div>
        <div className="confidence-bar">
          <div
            className="confidence-fill"
            style={{ width: `${confidence}%` }}
          />
        </div>
      </div>

      {/* Risk-Reward */}
      <div style={{
        display: "flex",
        justifyContent: "space-between",
        fontSize: "var(--text-xs)",
        color: "var(--text-secondary)",
        marginTop: "var(--space-3)",
      }}>
        <span>R:R Ratio: <strong style={{ color: "var(--text-primary)" }}>{signal.risk_reward_ratio?.toFixed(2)}:1</strong></span>
      </div>

      {/* Timing */}
      <div className="signal-timing">
        <span>⏰ Entry: {signal.entry_time_start} - {signal.entry_time_end}</span>
        <span>🏁 Exit by: {signal.exit_time}</span>
      </div>

      {/* Rationale */}
      <div style={{
        marginTop: "var(--space-4)",
        padding: "var(--space-3)",
        background: "rgba(0,0,0,0.2)",
        borderRadius: "var(--radius-sm)",
        fontSize: "var(--text-xs)",
        color: "var(--text-secondary)",
        lineHeight: 1.5,
      }}>
        💡 {signal.rationale}
      </div>

      {/* Execute Button */}
      <button
        className="btn-execute"
        onClick={() => onConfirm && onConfirm(signal)}
      >
        ⚡ Execute Trade
      </button>
    </div>
  );
}
