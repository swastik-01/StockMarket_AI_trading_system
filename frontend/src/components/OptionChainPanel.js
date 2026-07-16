"use client";

export default function OptionChainPanel({ data, expanded }) {
  if (!data) {
    return (
      <div style={{
        textAlign: "center",
        padding: "var(--space-10)",
        color: "var(--text-muted)",
      }}>
        <div style={{ fontSize: "3rem", marginBottom: "var(--space-4)" }}>📊</div>
        <p style={{ fontSize: "var(--text-sm)" }}>Click &quot;Load Chain&quot; to view the option chain.</p>
      </div>
    );
  }

  const chainData = data.chain || data;
  const chain = chainData.chain || [];
  const oiAnalysis = data.oi_analysis || {};

  return (
    <div>
      {/* Summary Bar */}
      <div style={{
        display: "grid",
        gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))",
        gap: "var(--space-4)",
        marginBottom: "var(--space-5)",
        padding: "var(--space-4)",
        background: "rgba(0,0,0,0.2)",
        borderRadius: "var(--radius-md)",
      }}>
        <SummaryItem label="Spot" value={`₹${chainData.spot_price?.toLocaleString("en-IN") || "-"}`} />
        <SummaryItem label="ATM Strike" value={chainData.atm_strike || "-"} />
        <SummaryItem label="Max Pain" value={chainData.max_pain || "-"} />
        <SummaryItem label="PCR" value={chainData.pcr?.toFixed(4) || "-"} color={
          chainData.pcr > 1.2 ? "var(--profit)" : chainData.pcr < 0.8 ? "var(--loss)" : "var(--neutral)"
        } />
        <SummaryItem label="CE OI" value={formatNumber(chainData.total_ce_oi)} />
        <SummaryItem label="PE OI" value={formatNumber(chainData.total_pe_oi)} />
        {oiAnalysis.support && <SummaryItem label="Support" value={oiAnalysis.support} color="var(--profit)" />}
        {oiAnalysis.resistance && <SummaryItem label="Resistance" value={oiAnalysis.resistance} color="var(--loss)" />}
      </div>

      {/* Option Chain Table */}
      <div className="option-chain-wrapper" style={{ maxHeight: expanded ? "none" : 500 }}>
        <table className="option-chain-table">
          <thead>
            <tr>
              <th colSpan="6" style={{ textAlign: "center", color: "var(--profit)" }}>CALLS (CE)</th>
              <th className="strike-col">STRIKE</th>
              <th colSpan="6" style={{ textAlign: "center", color: "var(--loss)" }}>PUTS (PE)</th>
            </tr>
            <tr>
              <th className="ce-side">OI Chg</th>
              <th className="ce-side">OI</th>
              <th className="ce-side">Vol</th>
              <th className="ce-side">IV%</th>
              <th className="ce-side">LTP</th>
              <th className="ce-side">Delta</th>
              <th className="strike-col">Strike</th>
              <th className="pe-side">Delta</th>
              <th className="pe-side">LTP</th>
              <th className="pe-side">IV%</th>
              <th className="pe-side">Vol</th>
              <th className="pe-side">OI</th>
              <th className="pe-side">OI Chg</th>
            </tr>
          </thead>
          <tbody>
            {chain.map((row, i) => (
              <tr key={i} className={row.is_atm ? "atm-row" : ""}>
                {/* CE Side */}
                <td className={`ce-side ${(row.ce?.oi_change || 0) > 0 ? "oi-positive" : "oi-negative"}`}>
                  {formatNumber(row.ce?.oi_change || 0)}
                </td>
                <td className="ce-side">{formatNumber(row.ce?.oi || 0)}</td>
                <td className="ce-side">{formatNumber(row.ce?.volume || 0)}</td>
                <td className="ce-side iv-high">{(row.ce?.iv || 0).toFixed(1)}</td>
                <td className="ce-side" style={{ fontWeight: 600, color: "var(--text-primary)" }}>
                  {(row.ce?.ltp || 0).toFixed(2)}
                </td>
                <td className="ce-side" style={{ fontSize: "var(--text-xs)" }}>
                  {row.ce?.greeks?.delta?.toFixed(3) || "-"}
                </td>
                
                {/* Strike */}
                <td className="strike-col">
                  {row.strike_price}
                  {row.is_atm && <span style={{ fontSize: "8px", display: "block", color: "var(--accent-secondary)" }}>ATM</span>}
                </td>
                
                {/* PE Side */}
                <td className="pe-side" style={{ fontSize: "var(--text-xs)" }}>
                  {row.pe?.greeks?.delta?.toFixed(3) || "-"}
                </td>
                <td className="pe-side" style={{ fontWeight: 600, color: "var(--text-primary)" }}>
                  {(row.pe?.ltp || 0).toFixed(2)}
                </td>
                <td className="pe-side iv-high">{(row.pe?.iv || 0).toFixed(1)}</td>
                <td className="pe-side">{formatNumber(row.pe?.volume || 0)}</td>
                <td className="pe-side">{formatNumber(row.pe?.oi || 0)}</td>
                <td className={`pe-side ${(row.pe?.oi_change || 0) > 0 ? "oi-positive" : "oi-negative"}`}>
                  {formatNumber(row.pe?.oi_change || 0)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function SummaryItem({ label, value, color }) {
  return (
    <div style={{ textAlign: "center" }}>
      <div style={{ fontSize: "var(--text-xs)", color: "var(--text-muted)", marginBottom: 2 }}>{label}</div>
      <div style={{
        fontSize: "var(--text-sm)",
        fontWeight: 700,
        fontFamily: "var(--font-mono)",
        color: color || "var(--text-primary)",
      }}>
        {value}
      </div>
    </div>
  );
}

function formatNumber(num) {
  if (!num) return "0";
  if (Math.abs(num) >= 100000) return `${(num / 100000).toFixed(1)}L`;
  if (Math.abs(num) >= 1000) return `${(num / 1000).toFixed(1)}K`;
  return num.toLocaleString("en-IN");
}
