"use client";

export default function Sidebar({ activeSection, onNavigate, wsConnected }) {
  const navItems = [
    { id: "dashboard", icon: "📊", label: "Dashboard" },
    { id: "option-chain", icon: "🔗", label: "Option Chain" },
    { id: "signals", icon: "🎯", label: "Trade Signals" },
    { id: "news", icon: "📰", label: "News & Sentiment" },
    { id: "portfolio", icon: "💼", label: "Portfolio" },
    { id: "agents", icon: "🤖", label: "Agent Control" },
    { id: "analytics", icon: "📈", label: "Analytics" },
  ];

  return (
    <aside className="sidebar">
      {/* Logo */}
      <div className="sidebar-logo">
        <div className="sidebar-logo-icon">⚡</div>
        <div>
          <h1>StockMarket AI</h1>
          <div className="subtitle">Multi-Agent Trading</div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="sidebar-nav">
        <div className="nav-section-title">Main</div>
        {navItems.slice(0, 4).map((item) => (
          <a
            key={item.id}
            className={`nav-item ${activeSection === item.id ? "active" : ""}`}
            onClick={() => onNavigate(item.id)}
          >
            <span className="nav-icon">{item.icon}</span>
            {item.label}
          </a>
        ))}

        <div className="nav-section-title">Trading</div>
        {navItems.slice(4).map((item) => (
          <a
            key={item.id}
            className={`nav-item ${activeSection === item.id ? "active" : ""}`}
            onClick={() => onNavigate(item.id)}
          >
            <span className="nav-icon">{item.icon}</span>
            {item.label}
          </a>
        ))}
      </nav>

      {/* Footer */}
      <div className="sidebar-footer">
        {/* Connection Status */}
        <div style={{ 
          display: "flex", 
          alignItems: "center", 
          gap: "var(--space-2)", 
          padding: "var(--space-2) var(--space-4)",
          marginBottom: "var(--space-3)",
          fontSize: "var(--text-xs)",
          color: wsConnected ? "var(--profit)" : "var(--text-muted)"
        }}>
          <span style={{
            width: 6,
            height: 6,
            borderRadius: "50%",
            background: wsConnected ? "var(--profit)" : "var(--loss)",
            animation: wsConnected ? "pulse 2s infinite" : "none",
          }} />
          {wsConnected ? "Connected" : "Disconnected"}
        </div>

        {/* Trading Mode */}
        <div className="trading-mode paper">
          <span className="trading-mode-dot" />
          📝 Paper Trading
        </div>
      </div>
    </aside>
  );
}
