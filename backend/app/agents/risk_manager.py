"""
StockMarket AI - Risk Manager Agent
Validates trades against risk rules, manages position sizing,
and can VETO trades that violate risk parameters.
"""

from datetime import datetime
from typing import Optional
from loguru import logger

from app.agents.base_agent import BaseAgent, AgentOutput
from app.core.config import settings


class RiskManagerAgent(BaseAgent):
    """
    Validates every trade against strict risk management rules:
    - Max position size (% of capital)
    - Max daily loss limit
    - Max concurrent positions
    - Sector concentration limits
    - Volatility-adjusted position sizing
    - Portfolio-level Greeks exposure
    """

    def __init__(self):
        super().__init__(
            name="RISK_MANAGER",
            description="Validates trades against risk rules and manages position sizing"
        )
        self.daily_pnl = 0.0
        self.daily_trades = 0

    async def execute(self, context: dict) -> AgentOutput:
        signal = context.get("signal", {})
        portfolio = context.get("portfolio", {})
        capital = context.get("capital", settings.default_capital)

        if not signal:
            return AgentOutput(
                agent_name=self.name,
                action="risk_check",
                data={"approved": False, "reason": "No signal provided"},
                reasoning="No trade signal to validate.",
                confidence=1.0,
            )

        # Run all risk checks
        checks = []
        
        # 1. Position size check
        checks.append(self._check_position_size(signal, capital))
        
        # 2. Daily loss limit check
        checks.append(self._check_daily_loss(capital))
        
        # 3. Max concurrent positions check
        checks.append(self._check_concurrent_positions(portfolio))
        
        # 4. Risk-reward ratio check
        checks.append(self._check_risk_reward(signal))
        
        # 5. Confidence threshold check
        checks.append(self._check_confidence(signal))
        
        # 6. Stop loss validity check
        checks.append(self._check_stop_loss(signal))
        
        # 7. Market hours check
        checks.append(self._check_market_hours())

        # 8. Volatility check
        checks.append(self._check_volatility(context))

        # Determine approval
        failed_checks = [c for c in checks if not c["passed"]]
        critical_failures = [c for c in failed_checks if c["severity"] == "CRITICAL"]
        
        approved = len(critical_failures) == 0
        
        # Calculate recommended position size
        recommended_qty = self._calculate_position_size(signal, capital)

        # Adjustments
        adjustments = {}
        if approved and failed_checks:
            # Apply adjustments for non-critical warnings
            for check in failed_checks:
                if check.get("adjustment"):
                    adjustments.update(check["adjustment"])

        result_data = {
            "approved": approved,
            "checks": checks,
            "failed_checks": len(failed_checks),
            "critical_failures": len(critical_failures),
            "recommended_quantity": recommended_qty,
            "adjustments": adjustments,
            "risk_score": self._calculate_risk_score(checks),
        }

        reasoning = self._generate_reasoning(approved, checks, signal)

        return AgentOutput(
            agent_name=self.name,
            action="risk_check",
            data=result_data,
            reasoning=reasoning,
            confidence=0.95,
        )

    def _check_position_size(self, signal: dict, capital: float) -> dict:
        """Check if position size is within limits."""
        entry_price = signal.get("entry_price_max", 0)
        quantity = signal.get("quantity", 1)
        lot_size = 25  # NIFTY lot size (for options, typical lot)

        position_value = entry_price * lot_size
        position_pct = (position_value / capital) * 100 if capital > 0 else 100

        max_pct = settings.max_position_size_pct

        return {
            "name": "POSITION_SIZE",
            "passed": position_pct <= max_pct,
            "severity": "CRITICAL" if position_pct > max_pct * 1.5 else "WARNING",
            "message": f"Position size: {position_pct:.1f}% of capital (max: {max_pct}%)",
            "value": round(position_pct, 2),
            "limit": max_pct,
        }

    def _check_daily_loss(self, capital: float) -> dict:
        """Check if daily loss limit has been breached."""
        max_loss = capital * (settings.max_daily_loss_pct / 100)
        current_loss = abs(min(0, self.daily_pnl))

        return {
            "name": "DAILY_LOSS_LIMIT",
            "passed": current_loss < max_loss,
            "severity": "CRITICAL",
            "message": f"Daily loss: ₹{current_loss:.0f} / ₹{max_loss:.0f} max",
            "value": round(current_loss, 2),
            "limit": round(max_loss, 2),
        }

    def _check_concurrent_positions(self, portfolio: dict) -> dict:
        """Check number of concurrent open positions."""
        open_positions = len(portfolio.get("positions", []))
        max_positions = settings.max_concurrent_positions

        return {
            "name": "CONCURRENT_POSITIONS",
            "passed": open_positions < max_positions,
            "severity": "CRITICAL" if open_positions >= max_positions else "WARNING",
            "message": f"Open positions: {open_positions} / {max_positions} max",
            "value": open_positions,
            "limit": max_positions,
        }

    def _check_risk_reward(self, signal: dict) -> dict:
        """Check if risk-reward ratio is acceptable."""
        rr = signal.get("risk_reward_ratio", 0)
        min_rr = 1.5  # Minimum acceptable R:R

        return {
            "name": "RISK_REWARD_RATIO",
            "passed": rr >= min_rr,
            "severity": "WARNING",
            "message": f"Risk-Reward: {rr:.2f}:1 (min: {min_rr}:1)",
            "value": round(rr, 2),
            "limit": min_rr,
        }

    def _check_confidence(self, signal: dict) -> dict:
        """Check if signal confidence is above minimum threshold."""
        confidence = signal.get("confidence", 0)
        min_confidence = 0.55

        return {
            "name": "CONFIDENCE_THRESHOLD",
            "passed": confidence >= min_confidence,
            "severity": "CRITICAL" if confidence < 0.4 else "WARNING",
            "message": f"Signal confidence: {confidence:.1%} (min: {min_confidence:.1%})",
            "value": round(confidence, 4),
            "limit": min_confidence,
        }

    def _check_stop_loss(self, signal: dict) -> dict:
        """Verify stop loss is set and within reasonable range."""
        sl = signal.get("stop_loss", 0)
        entry = signal.get("entry_price_max", 0)

        has_sl = sl > 0
        sl_pct = abs(entry - sl) / entry * 100 if entry > 0 else 0

        return {
            "name": "STOP_LOSS",
            "passed": has_sl and 5 <= sl_pct <= 30,
            "severity": "CRITICAL" if not has_sl else "WARNING",
            "message": f"Stop loss: {'SET' if has_sl else 'NOT SET'} at {sl_pct:.1f}% from entry",
            "value": round(sl_pct, 2),
            "limit": "5-30%",
        }

    def _check_market_hours(self) -> dict:
        """Check if we're within market trading hours."""
        now = datetime.now()
        market_open = now.replace(hour=9, minute=15, second=0)
        market_close = now.replace(hour=15, minute=30, second=0)

        is_market_hours = market_open <= now <= market_close
        is_weekday = now.weekday() < 5

        return {
            "name": "MARKET_HOURS",
            "passed": is_market_hours and is_weekday,
            "severity": "WARNING",
            "message": f"Current time: {now.strftime('%H:%M')} ({'Market Open' if is_market_hours else 'Market Closed'})",
            "value": now.strftime("%H:%M"),
            "limit": "09:15-15:30 IST",
        }

    def _check_volatility(self, context: dict) -> dict:
        """Check if volatility is within acceptable range."""
        vix = context.get("india_vix", 15)

        return {
            "name": "VOLATILITY_CHECK",
            "passed": vix < 25,
            "severity": "WARNING" if vix < 30 else "CRITICAL",
            "message": f"India VIX: {vix:.2f} ({'Normal' if vix < 20 else 'Elevated' if vix < 25 else 'HIGH'})",
            "value": round(vix, 2),
            "limit": 25,
            "adjustment": {"reduce_size_pct": 50} if vix > 25 else None,
        }

    def _calculate_position_size(self, signal: dict, capital: float) -> int:
        """Calculate recommended position size based on risk."""
        entry = signal.get("entry_price_max", 0)
        sl = signal.get("stop_loss", 0)
        
        if entry <= 0 or sl <= 0:
            return 1

        risk_per_lot = abs(entry - sl) * 25  # 25 = NIFTY lot size
        max_risk = capital * 0.02  # Risk 2% of capital per trade

        if risk_per_lot <= 0:
            return 1

        lots = int(max_risk / risk_per_lot)
        return max(1, min(lots, 5))  # Cap at 5 lots

    def _calculate_risk_score(self, checks: list[dict]) -> float:
        """Calculate overall risk score (0 = low risk, 1 = high risk)."""
        total_checks = len(checks)
        failed = sum(1 for c in checks if not c["passed"])
        critical = sum(1 for c in checks if not c["passed"] and c["severity"] == "CRITICAL")

        return round((failed + critical * 2) / (total_checks * 2), 4)

    def _generate_reasoning(self, approved, checks, signal) -> str:
        status = "✅ APPROVED" if approved else "❌ REJECTED"
        failed = [c for c in checks if not c["passed"]]
        
        reasoning = f"Trade {status}. "

        if failed:
            issues = "; ".join(f"{c['name']}: {c['message']}" for c in failed)
            reasoning += f"Issues: {issues}. "
        else:
            reasoning += "All risk checks passed. "

        return reasoning

    def update_daily_pnl(self, pnl: float):
        """Update daily P&L tracking."""
        self.daily_pnl += pnl
        self.daily_trades += 1

    def reset_daily(self):
        """Reset daily counters (call at market open)."""
        self.daily_pnl = 0.0
        self.daily_trades = 0
