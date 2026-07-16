"use client";

const AGENT_DISPLAY = {
  NEWS_ANALYST: { icon: "📰", label: "News Analyst", color: "#3b82f6" },
  SENTIMENT: { icon: "🎭", label: "Sentiment Agent", color: "#8b5cf6" },
  MACRO_ANALYST: { icon: "🌍", label: "Macro Analyst", color: "#06b6d4" },
  TECHNICAL_ANALYST: { icon: "📈", label: "Technical Analyst", color: "#f59e0b" },
  OPTIONS_STRATEGIST: { icon: "🎯", label: "Options Strategist", color: "#10b981" },
  GREEKS_CALCULATOR: { icon: "Δ", label: "Greeks Calculator", color: "#ec4899" },
  STRATEGY: { icon: "🧠", label: "Strategy Agent", color: "#6366f1" },
  RISK_MANAGER: { icon: "🛡️", label: "Risk Manager", color: "#ef4444" },
  EXECUTION: { icon: "⚡", label: "Execution Agent", color: "#f97316" },
};

export default function AgentStatus({ agents, expanded }) {
  if (!agents || agents.length === 0) {
    // Show all agents with default idle status
    const defaultAgents = Object.entries(AGENT_DISPLAY).map(([name, info]) => ({
      name,
      status: "idle",
      tasks_completed: 0,
      avg_execution_time_ms: 0,
      last_run: null,
    }));

    return <AgentList agents={defaultAgents} expanded={expanded} />;
  }

  return <AgentList agents={agents} expanded={expanded} />;
}

function AgentList({ agents, expanded }) {
  return (
    <div style={{
      display: "flex",
      flexDirection: expanded ? "row" : "column",
      flexWrap: expanded ? "wrap" : "nowrap",
      gap: "var(--space-3)",
    }}>
      {agents.map((agent, i) => {
        const display = AGENT_DISPLAY[agent.name] || { icon: "🤖", label: agent.name, color: "#6366f1" };
        
        return (
          <div key={i} className="agent-card animate-fade-in" style={{
            animationDelay: `${i * 80}ms`,
            flex: expanded ? "1 1 280px" : "none",
          }}>
            <div style={{
              width: 36,
              height: 36,
              borderRadius: "var(--radius-md)",
              background: `${display.color}15`,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontSize: "1.1rem",
              flexShrink: 0,
            }}>
              {display.icon}
            </div>

            <div className="agent-info">
              <div className="agent-name">{display.label}</div>
              <div className="agent-task">
                {agent.status === "running" ? "Processing..." : 
                 agent.tasks_completed > 0 ? `${agent.tasks_completed} tasks completed` : "Idle"}
              </div>
            </div>

            <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", gap: 4 }}>
              <span className={`agent-status-dot ${agent.status}`} />
              {agent.avg_execution_time_ms > 0 && (
                <span className="agent-time">{agent.avg_execution_time_ms.toFixed(0)}ms</span>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
