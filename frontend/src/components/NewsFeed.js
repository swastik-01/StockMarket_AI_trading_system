"use client";

export default function NewsFeed({ items, expanded }) {
  if (!items || items.length === 0) {
    return (
      <div style={{
        textAlign: "center",
        padding: "var(--space-8)",
        color: "var(--text-muted)",
      }}>
        <div style={{ fontSize: "2rem", marginBottom: "var(--space-3)" }}>📰</div>
        <p style={{ fontSize: "var(--text-sm)" }}>No news yet. Run AI analysis to fetch latest news.</p>
      </div>
    );
  }

  const displayItems = expanded ? items : items.slice(0, 8);

  return (
    <div style={{
      display: "flex",
      flexDirection: "column",
      maxHeight: expanded ? "none" : 400,
      overflowY: "auto",
    }}>
      {displayItems.map((item, i) => (
        <div key={i} className="news-item animate-fade-in" style={{ animationDelay: `${i * 50}ms` }}>
          <span className={`news-impact-dot ${(item.impact || "low").toLowerCase()}`} />
          <div style={{ flex: 1 }}>
            <div className="news-title">{item.title}</div>
            <div className="news-meta">
              <span>{item.source || "Unknown"}</span>
              <span>•</span>
              {item.sentiment_score !== undefined && (
                <span className={`sentiment-badge ${
                  item.sentiment_score > 0.2 ? "bullish" :
                  item.sentiment_score < -0.2 ? "bearish" : "neutral-sent"
                }`}>
                  {item.sentiment_score > 0.2 ? "🟢 Bullish" :
                   item.sentiment_score < -0.2 ? "🔴 Bearish" : "⚪ Neutral"}
                  {item.sentiment_score !== undefined && ` (${(item.sentiment_score).toFixed(2)})`}
                </span>
              )}
              {item.sentiment_level && (
                <span className={`sentiment-badge ${
                  item.sentiment_level.includes("BULLISH") ? "bullish" :
                  item.sentiment_level.includes("BEARISH") ? "bearish" : "neutral-sent"
                }`}>
                  {item.sentiment_level.replace("_", " ")}
                </span>
              )}
              {item.impact && (
                <span style={{
                  fontSize: "var(--text-xs)",
                  padding: "1px 6px",
                  borderRadius: "var(--radius-full)",
                  background: item.impact === "HIGH" ? "var(--loss-bg)" :
                              item.impact === "MEDIUM" ? "var(--neutral-bg)" : "rgba(99,102,241,0.1)",
                  color: item.impact === "HIGH" ? "var(--loss)" :
                         item.impact === "MEDIUM" ? "var(--neutral)" : "var(--accent-primary)",
                  fontWeight: 600,
                }}>
                  {item.impact}
                </span>
              )}
            </div>
            {item.affected_symbols && item.affected_symbols.length > 0 && (
              <div style={{
                display: "flex",
                gap: "var(--space-1)",
                marginTop: "var(--space-2)",
                flexWrap: "wrap",
              }}>
                {item.affected_symbols.map((sym, j) => (
                  <span key={j} style={{
                    fontSize: "10px",
                    padding: "1px 6px",
                    borderRadius: "var(--radius-full)",
                    background: "rgba(99,102,241,0.1)",
                    color: "var(--accent-primary)",
                    fontWeight: 600,
                  }}>
                    {sym}
                  </span>
                ))}
              </div>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
