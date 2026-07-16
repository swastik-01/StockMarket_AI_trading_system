"use client";

const ACTIVITY_ICONS = {
  system: { emoji: "💻", bg: "rgba(99,102,241,0.12)" },
  research: { emoji: "🔍", bg: "rgba(59,130,246,0.12)" },
  signal: { emoji: "🎯", bg: "rgba(16,185,129,0.12)" },
  risk: { emoji: "🛡️", bg: "rgba(245,158,11,0.12)" },
  trade: { emoji: "⚡", bg: "rgba(139,92,246,0.12)" },
  news: { emoji: "📰", bg: "rgba(6,182,212,0.12)" },
};

export default function ActivityFeed({ activities }) {
  if (!activities || activities.length === 0) {
    return (
      <div style={{
        textAlign: "center",
        padding: "var(--space-8)",
        color: "var(--text-muted)",
        fontSize: "var(--text-sm)",
      }}>
        <div style={{ fontSize: "2rem", marginBottom: "var(--space-3)" }}>⚡</div>
        Waiting for activity...
      </div>
    );
  }

  return (
    <div className="activity-feed">
      {activities.map((activity, i) => {
        const icon = ACTIVITY_ICONS[activity.type] || ACTIVITY_ICONS.system;

        return (
          <div key={i} className="activity-item">
            <div className="activity-icon" style={{ background: icon.bg }}>
              {icon.emoji}
            </div>
            <span className="activity-text">{activity.text}</span>
            <span className="activity-time">{activity.time}</span>
          </div>
        );
      })}
    </div>
  );
}
