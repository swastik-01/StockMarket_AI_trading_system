"use client";

export default function MarketOverview({ data, loading }) {
  if (loading || !data) {
    return (
      <>
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="stat-card">
            <div className="skeleton" style={{ width: "60%", height: 16, marginBottom: 8 }} />
            <div className="skeleton" style={{ width: "80%", height: 36, marginBottom: 8 }} />
            <div className="skeleton" style={{ width: "40%", height: 14 }} />
          </div>
        ))}
      </>
    );
  }

  const nifty = data.indices?.NIFTY || {};
  const bankNifty = data.indices?.BANKNIFTY || {};

  const stats = [
    {
      label: "NIFTY 50",
      value: `₹${(nifty.ltp || 0).toLocaleString("en-IN")}`,
      change: "+0.42%",
      changeType: "positive",
      icon: "📈",
    },
    {
      label: "BANK NIFTY",
      value: `₹${(bankNifty.ltp || 0).toLocaleString("en-IN")}`,
      change: "-0.15%",
      changeType: "negative",
      icon: "🏦",
    },
    {
      label: "Market Status",
      value: data.market_status || "CLOSED",
      change: data.trading_mode === "paper" ? "Paper Mode" : "Live",
      changeType: data.market_status === "OPEN" ? "positive" : "negative",
      icon: data.market_status === "OPEN" ? "🟢" : "🔴",
    },
    {
      label: "AI Signals Today",
      value: "0",
      change: "Run pipeline to generate",
      changeType: "neutral",
      icon: "🤖",
    },
  ];

  return (
    <>
      {stats.map((stat, i) => (
        <div key={i} className="stat-card animate-fade-in" style={{ animationDelay: `${i * 100}ms` }}>
          <div className="stat-label">
            <span>{stat.icon}</span>
            {stat.label}
          </div>
          <div className={`stat-value ${stat.changeType === "positive" ? "profit" : stat.changeType === "negative" ? "loss" : ""}`}>
            {stat.value}
          </div>
          <div className={`stat-change ${stat.changeType}`}>
            {stat.change}
          </div>
        </div>
      ))}
    </>
  );
}
