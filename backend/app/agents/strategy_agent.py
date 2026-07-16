"""
StockMarket AI - Strategy Agent
Synthesizes inputs from all research and analysis agents to generate specific trade signals.
"""

from datetime import datetime, timedelta
from typing import Optional
from loguru import logger

from app.agents.base_agent import BaseAgent, AgentOutput


class StrategyAgent(BaseAgent):
    """
    Master strategy agent that synthesizes inputs from:
    - News Analyst (market events)
    - Sentiment Agent (sentiment scores)
    - Technical Analyst (directional bias)
    - Option Chain data (OI, IV, Greeks, Max Pain)
    
    Produces specific, actionable trade recommendations with:
    - Exact instrument (symbol, strike, expiry, CE/PE)
    - Entry price range
    - Target price
    - Stop loss
    - Entry/exit timing
    - Confidence score
    """

    def __init__(self):
        super().__init__(
            name="STRATEGY",
            description="Synthesizes all agent inputs into trade recommendations"
        )

    async def execute(self, context: dict) -> AgentOutput:
        # Extract inputs from other agents
        news_data = context.get("news_analysis", {})
        sentiment_data = context.get("sentiment_analysis", {})
        technical_data = context.get("technical_analysis", {})
        option_chain = context.get("option_chain", {})
        oi_analysis = context.get("oi_analysis", {})

        spot_price = technical_data.get("spot_price", 0) or option_chain.get("spot_price", 0)
        symbol = context.get("symbol", "NIFTY")

        # Step 1: Determine market direction
        direction, direction_confidence = self._determine_direction(
            sentiment_data, technical_data, oi_analysis
        )

        # Step 2: Select optimal strike
        strike_selection = self._select_strike(
            direction, spot_price, option_chain, oi_analysis
        )

        # Step 3: Calculate entry/exit prices
        pricing = self._calculate_pricing(
            direction, strike_selection, option_chain, technical_data
        )

        # Step 4: Determine timing
        timing = self._determine_timing(
            news_data, sentiment_data, technical_data
        )

        # Step 5: Select strategy type
        strategy_type = self._select_strategy(
            direction, direction_confidence, option_chain
        )

        # Step 6: Build signal
        signal = {
            "symbol": symbol,
            "option_type": strike_selection["option_type"],
            "strike_price": strike_selection["strike"],
            "expiry_date": option_chain.get("expiry_date", ""),
            "action": "BUY" if direction in ["BULLISH", "BEARISH"] else "HOLD",
            "entry_price_min": pricing["entry_min"],
            "entry_price_max": pricing["entry_max"],
            "target_price": pricing["target"],
            "stop_loss": pricing["stop_loss"],
            "entry_time_start": timing["entry_start"],
            "entry_time_end": timing["entry_end"],
            "exit_time": timing["exit_by"],
            "confidence": direction_confidence,
            "risk_reward_ratio": pricing["risk_reward"],
            "strategy_name": strategy_type,
            "rationale": self._build_rationale(
                direction, sentiment_data, technical_data, oi_analysis, strike_selection
            ),
            "agent_inputs": {
                "sentiment": sentiment_data.get("aggregate_sentiment", 0),
                "technical_bias": technical_data.get("bias", "NEUTRAL"),
                "pcr": oi_analysis.get("pcr", 0),
                "max_pain": oi_analysis.get("max_pain", 0),
                "support": oi_analysis.get("support", 0),
                "resistance": oi_analysis.get("resistance", 0),
            },
        }

        return AgentOutput(
            agent_name=self.name,
            action="generate_signal",
            data={"signal": signal},
            reasoning=signal["rationale"],
            confidence=direction_confidence,
        )

    def _determine_direction(self, sentiment, technical, oi) -> tuple[str, float]:
        """Combine all inputs to determine market direction."""
        scores = []
        weights = []

        # Technical bias (40% weight)
        tech_bias = technical.get("bias_score", 0)
        scores.append(tech_bias)
        weights.append(0.40)

        # Sentiment (25% weight)
        sent_score = sentiment.get("aggregate_sentiment", 0)
        scores.append(sent_score)
        weights.append(0.25)

        # OI analysis (35% weight - very important for options)
        pcr = oi.get("pcr", 1.0)
        pcr_signal = 0
        if pcr > 1.3:
            pcr_signal = 0.5  # Bullish
        elif pcr < 0.7:
            pcr_signal = -0.5  # Bearish
        scores.append(pcr_signal)
        weights.append(0.35)

        # Weighted score
        weighted_score = sum(s * w for s, w in zip(scores, weights))
        
        # Confidence based on agreement between signals
        signs = [1 if s > 0.1 else (-1 if s < -0.1 else 0) for s in scores]
        agreement = abs(sum(signs)) / len(signs)
        confidence = min(0.95, 0.4 + agreement * 0.3 + abs(weighted_score) * 0.3)

        if weighted_score > 0.1:
            return "BULLISH", confidence
        elif weighted_score < -0.1:
            return "BEARISH", confidence
        else:
            return "NEUTRAL", max(0.3, confidence * 0.6)

    def _select_strike(self, direction, spot, chain_data, oi) -> dict:
        """Select optimal strike based on direction and OI analysis."""
        chain = chain_data.get("chain", [])
        atm = chain_data.get("atm_strike", spot)

        # Step size based on index
        step = 50  # NIFTY step

        if direction == "BULLISH":
            # Buy CE: slightly OTM for better risk/reward
            target_strike = atm + step  # 1 strike OTM
            option_type = "CE"
        elif direction == "BEARISH":
            # Buy PE: slightly OTM
            target_strike = atm - step
            option_type = "PE"
        else:
            # Neutral: ATM straddle or no trade
            target_strike = atm
            option_type = "CE"

        # Find best strike from chain
        best_strike = target_strike
        if chain:
            available_strikes = [row.get("strike_price", 0) for row in chain if isinstance(row, dict)]
            if not available_strikes:
                available_strikes = [row.strike_price for row in chain if hasattr(row, 'strike_price')]
            if available_strikes:
                best_strike = min(available_strikes, key=lambda s: abs(s - target_strike))

        return {
            "strike": best_strike,
            "option_type": option_type,
            "moneyness": "ATM" if abs(best_strike - atm) <= step else ("ITM" if (direction == "BULLISH" and best_strike < atm) or (direction == "BEARISH" and best_strike > atm) else "OTM"),
        }

    def _calculate_pricing(self, direction, strike_sel, chain_data, technical) -> dict:
        """Calculate entry, target, and stop-loss prices."""
        chain = chain_data.get("chain", [])
        option_type = strike_sel["option_type"]
        strike = strike_sel["strike"]

        # Find the option's current price from chain
        option_price = 0
        for row in chain:
            sp = row.get("strike_price", 0) if isinstance(row, dict) else getattr(row, 'strike_price', 0)
            if sp == strike:
                if isinstance(row, dict):
                    side = row.get("ce" if option_type == "CE" else "pe", {})
                    option_price = side.get("ltp", 0) if isinstance(side, dict) else getattr(side, 'ltp', 0)
                else:
                    side = getattr(row, "ce" if option_type == "CE" else "pe", None)
                    option_price = getattr(side, 'ltp', 0) if side else 0
                break

        if option_price <= 0:
            option_price = 150  # Default estimate

        # Entry range: ±2% of current price
        entry_min = round(option_price * 0.98, 2)
        entry_max = round(option_price * 1.02, 2)

        # Target: 30-50% upside for high confidence, 15-25% for moderate
        target = round(option_price * 1.35, 2)

        # Stop loss: 15-20% downside
        stop_loss = round(option_price * 0.82, 2)

        # Risk-reward ratio
        reward = target - option_price
        risk = option_price - stop_loss
        rr_ratio = round(reward / risk, 2) if risk > 0 else 0

        return {
            "entry_min": entry_min,
            "entry_max": entry_max,
            "target": target,
            "stop_loss": stop_loss,
            "risk_reward": rr_ratio,
        }

    def _determine_timing(self, news, sentiment, technical) -> dict:
        """Determine optimal entry and exit timing."""
        now = datetime.now()
        market_open = now.replace(hour=9, minute=15, second=0, microsecond=0)
        market_close = now.replace(hour=15, minute=30, second=0, microsecond=0)

        # Default: entry in first 30 mins after market opens
        entry_start = "09:30"
        entry_end = "10:00"
        exit_by = "14:30"

        # If high-impact news, wait for initial volatility to settle
        high_impact = news.get("high_impact_count", 0)
        if high_impact >= 2:
            entry_start = "10:00"
            entry_end = "10:30"

        # If sentiment is strongly trending, enter earlier
        sent_level = sentiment.get("sentiment_level", "NEUTRAL")
        if sent_level in ["EXTREME_BULLISH", "EXTREME_BEARISH"]:
            entry_start = "09:20"
            entry_end = "09:35"

        return {
            "entry_start": entry_start,
            "entry_end": entry_end,
            "exit_by": exit_by,
        }

    def _select_strategy(self, direction, confidence, chain_data) -> str:
        """Select the optimal strategy type."""
        iv_avg = 0
        chain = chain_data.get("chain", [])
        
        if direction == "NEUTRAL":
            return "NO_TRADE"

        if confidence >= 0.75:
            return f"DIRECTIONAL_{direction}_BUY"
        elif confidence >= 0.55:
            if direction == "BULLISH":
                return "BULL_CALL_SPREAD"
            else:
                return "BEAR_PUT_SPREAD"
        else:
            return "WAIT_FOR_CONFIRMATION"

    def _build_rationale(self, direction, sentiment, technical, oi, strike) -> str:
        """Build human-readable rationale for the recommendation."""
        parts = []

        parts.append(f"Market direction: {direction}.")

        # Technical
        tech_bias = technical.get("bias", "NEUTRAL")
        rsi = technical.get("indicators", {}).get("rsi", 50)
        parts.append(f"Technical bias is {tech_bias} (RSI: {rsi}).")

        # Sentiment
        sent = sentiment.get("aggregate_sentiment", 0)
        sent_level = sentiment.get("sentiment_level", "NEUTRAL")
        parts.append(f"News sentiment: {sent_level} (score: {sent:.3f}).")

        # OI analysis
        pcr = oi.get("pcr", 0)
        support = oi.get("support", 0)
        resistance = oi.get("resistance", 0)
        parts.append(
            f"OI analysis: PCR={pcr:.2f} ({oi.get('pcr_interpretation', 'N/A')}). "
            f"Support at {support}, Resistance at {resistance}."
        )

        # Strike selection
        parts.append(
            f"Selected {strike['option_type']} {strike['strike']} "
            f"({strike['moneyness']})."
        )

        return " ".join(parts)
