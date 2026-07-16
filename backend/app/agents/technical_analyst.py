"""
StockMarket AI - Technical Analyst Agent
Multi-timeframe technical analysis with pattern recognition and indicator analysis.
"""

from datetime import datetime
from typing import Optional
import numpy as np
from loguru import logger

from app.agents.base_agent import BaseAgent, AgentOutput


class TechnicalAnalystAgent(BaseAgent):
    """
    Performs multi-timeframe technical analysis on the underlying index.
    Identifies support/resistance, calculates indicators, and generates directional bias.
    """

    def __init__(self):
        super().__init__(
            name="TECHNICAL_ANALYST",
            description="Multi-timeframe technical analysis with pattern recognition"
        )

    async def execute(self, context: dict) -> AgentOutput:
        price_data = context.get("price_data", [])
        symbol = context.get("symbol", "NIFTY")
        spot_price = context.get("spot_price", 0)

        if not price_data or len(price_data) < 20:
            return self._fallback_analysis(symbol, spot_price)

        # Calculate all indicators
        closes = np.array([d.get("close", 0) for d in price_data])
        highs = np.array([d.get("high", 0) for d in price_data])
        lows = np.array([d.get("low", 0) for d in price_data])
        volumes = np.array([d.get("volume", 0) for d in price_data])

        indicators = {
            "rsi": self._calculate_rsi(closes),
            "macd": self._calculate_macd(closes),
            "bollinger": self._calculate_bollinger(closes),
            "ema_9": self._ema(closes, 9),
            "ema_21": self._ema(closes, 21),
            "ema_50": self._ema(closes, 50) if len(closes) >= 50 else None,
            "sma_200": self._sma(closes, 200) if len(closes) >= 200 else None,
            "vwap": self._calculate_vwap(closes, volumes, highs, lows),
            "supertrend": self._calculate_supertrend(closes, highs, lows),
            "atr": self._calculate_atr(highs, lows, closes),
        }

        # Support/Resistance levels
        support_resistance = self._find_support_resistance(highs, lows, closes)

        # Generate directional bias
        bias, bias_score = self._calculate_bias(closes, indicators)

        # Identify patterns
        patterns = self._identify_patterns(closes, highs, lows)

        return AgentOutput(
            agent_name=self.name,
            action="technical_analysis",
            data={
                "symbol": symbol,
                "spot_price": float(closes[-1]),
                "bias": bias,
                "bias_score": round(bias_score, 4),
                "indicators": {k: v for k, v in indicators.items() if v is not None},
                "support_levels": support_resistance["support"],
                "resistance_levels": support_resistance["resistance"],
                "patterns": patterns,
                "trend": self._determine_trend(closes),
                "momentum": self._classify_momentum(indicators.get("rsi", 50)),
            },
            reasoning=self._generate_reasoning(bias, bias_score, indicators, patterns),
            confidence=min(0.92, 0.5 + abs(bias_score) * 0.5),
        )

    def _fallback_analysis(self, symbol: str, spot: float) -> AgentOutput:
        """Provide basic analysis when insufficient data is available."""
        return AgentOutput(
            agent_name=self.name,
            action="technical_analysis",
            data={
                "symbol": symbol,
                "spot_price": spot,
                "bias": "NEUTRAL",
                "bias_score": 0.0,
                "indicators": {},
                "support_levels": [round(spot * 0.99, 2), round(spot * 0.98, 2)],
                "resistance_levels": [round(spot * 1.01, 2), round(spot * 1.02, 2)],
                "patterns": [],
                "trend": "INSUFFICIENT_DATA",
            },
            reasoning="Insufficient price data for full technical analysis. Using estimated levels.",
            confidence=0.3,
        )

    def _calculate_rsi(self, closes: np.ndarray, period: int = 14) -> float:
        """Calculate RSI (Relative Strength Index)."""
        if len(closes) < period + 1:
            return 50.0

        deltas = np.diff(closes)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)

        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])

        if avg_loss == 0:
            return 100.0
        rs = avg_gain / avg_loss
        return round(100.0 - (100.0 / (1.0 + rs)), 2)

    def _calculate_macd(self, closes: np.ndarray) -> dict:
        """Calculate MACD indicator."""
        if len(closes) < 26:
            return {"macd_line": 0, "signal_line": 0, "histogram": 0}

        ema12 = self._ema(closes, 12)
        ema26 = self._ema(closes, 26)
        macd_line = ema12 - ema26

        # Simple approximation for signal line
        signal = self._ema(np.array([macd_line]), 9) if abs(macd_line) > 0 else 0

        return {
            "macd_line": round(macd_line, 4),
            "signal_line": round(signal, 4),
            "histogram": round(macd_line - signal, 4),
            "crossover": "BULLISH" if macd_line > signal else "BEARISH",
        }

    def _calculate_bollinger(self, closes: np.ndarray, period: int = 20) -> dict:
        """Calculate Bollinger Bands."""
        if len(closes) < period:
            return {"upper": 0, "middle": 0, "lower": 0, "width": 0}

        sma = np.mean(closes[-period:])
        std = np.std(closes[-period:])

        upper = sma + 2 * std
        lower = sma - 2 * std
        current = closes[-1]

        position = "MIDDLE"
        if current >= upper:
            position = "ABOVE_UPPER"
        elif current <= lower:
            position = "BELOW_LOWER"
        elif current > sma:
            position = "UPPER_HALF"
        else:
            position = "LOWER_HALF"

        return {
            "upper": round(upper, 2),
            "middle": round(sma, 2),
            "lower": round(lower, 2),
            "width": round((upper - lower) / sma * 100, 4),
            "position": position,
        }

    def _calculate_vwap(self, closes, volumes, highs, lows) -> float:
        """Calculate Volume Weighted Average Price."""
        if len(closes) == 0 or np.sum(volumes) == 0:
            return 0.0
        typical_price = (highs + lows + closes) / 3
        return round(float(np.sum(typical_price * volumes) / np.sum(volumes)), 2)

    def _calculate_supertrend(self, closes, highs, lows, period: int = 10, multiplier: float = 3.0) -> dict:
        """Calculate SuperTrend indicator."""
        atr = self._calculate_atr(highs, lows, closes, period)
        current = closes[-1]

        upper_band = ((highs[-1] + lows[-1]) / 2) + multiplier * atr
        lower_band = ((highs[-1] + lows[-1]) / 2) - multiplier * atr

        # Simplified: if price > upper band = bullish trend
        trend = "BULLISH" if current > lower_band else "BEARISH"

        return {
            "value": round(lower_band if trend == "BULLISH" else upper_band, 2),
            "trend": trend,
        }

    def _calculate_atr(self, highs, lows, closes, period: int = 14) -> float:
        """Calculate Average True Range."""
        if len(closes) < 2:
            return 0.0

        tr_list = []
        for i in range(1, min(period + 1, len(closes))):
            tr = max(
                highs[i] - lows[i],
                abs(highs[i] - closes[i - 1]),
                abs(lows[i] - closes[i - 1])
            )
            tr_list.append(tr)

        return round(float(np.mean(tr_list)), 2) if tr_list else 0.0

    def _ema(self, data: np.ndarray, period: int) -> float:
        """Calculate Exponential Moving Average (latest value)."""
        if len(data) < period:
            return float(np.mean(data))
        
        multiplier = 2.0 / (period + 1)
        ema_val = float(np.mean(data[:period]))
        
        for price in data[period:]:
            ema_val = (float(price) - ema_val) * multiplier + ema_val
        
        return round(ema_val, 2)

    def _sma(self, data: np.ndarray, period: int) -> float:
        """Calculate Simple Moving Average (latest value)."""
        if len(data) < period:
            return float(np.mean(data))
        return round(float(np.mean(data[-period:])), 2)

    def _find_support_resistance(self, highs, lows, closes) -> dict:
        """Find key support and resistance levels using pivot points."""
        if len(closes) < 5:
            current = closes[-1] if len(closes) > 0 else 0
            return {
                "support": [round(current * 0.99, 2)],
                "resistance": [round(current * 1.01, 2)],
            }

        # Use classic pivot points
        h = float(np.max(highs[-20:]))
        l = float(np.min(lows[-20:]))
        c = float(closes[-1])
        pivot = (h + l + c) / 3

        r1 = 2 * pivot - l
        r2 = pivot + (h - l)
        r3 = h + 2 * (pivot - l)

        s1 = 2 * pivot - h
        s2 = pivot - (h - l)
        s3 = l - 2 * (h - pivot)

        return {
            "pivot": round(pivot, 2),
            "support": [round(s1, 2), round(s2, 2), round(s3, 2)],
            "resistance": [round(r1, 2), round(r2, 2), round(r3, 2)],
        }

    def _calculate_bias(self, closes, indicators) -> tuple[str, float]:
        """Calculate overall directional bias from multiple indicators."""
        score = 0.0
        factors = 0

        # RSI
        rsi = indicators.get("rsi", 50)
        if rsi > 60:
            score += 0.3
        elif rsi < 40:
            score -= 0.3
        factors += 1

        # MACD
        macd = indicators.get("macd", {})
        if macd.get("crossover") == "BULLISH":
            score += 0.25
        elif macd.get("crossover") == "BEARISH":
            score -= 0.25
        factors += 1

        # EMA crossover
        ema9 = indicators.get("ema_9", 0)
        ema21 = indicators.get("ema_21", 0)
        if ema9 and ema21:
            if ema9 > ema21:
                score += 0.2
            else:
                score -= 0.2
            factors += 1

        # Price vs VWAP
        vwap = indicators.get("vwap", 0)
        current = float(closes[-1])
        if vwap > 0:
            if current > vwap:
                score += 0.15
            else:
                score -= 0.15
            factors += 1

        # SuperTrend
        st = indicators.get("supertrend", {})
        if st.get("trend") == "BULLISH":
            score += 0.2
        elif st.get("trend") == "BEARISH":
            score -= 0.2
        factors += 1

        # Bollinger position
        bb = indicators.get("bollinger", {})
        if bb.get("position") == "BELOW_LOWER":
            score += 0.1  # Oversold = potential bounce
        elif bb.get("position") == "ABOVE_UPPER":
            score -= 0.1  # Overbought = potential pullback

        normalized = score / max(factors, 1)

        if normalized > 0.15:
            bias = "BULLISH"
        elif normalized < -0.15:
            bias = "BEARISH"
        else:
            bias = "NEUTRAL"

        return bias, normalized

    def _identify_patterns(self, closes, highs, lows) -> list[dict]:
        """Identify basic chart patterns."""
        patterns = []

        if len(closes) < 10:
            return patterns

        # Doji detection (last candle)
        body = abs(closes[-1] - closes[-2]) if len(closes) >= 2 else 0
        range_val = highs[-1] - lows[-1] if len(highs) > 0 else 1
        if range_val > 0 and body / range_val < 0.1:
            patterns.append({"pattern": "DOJI", "significance": "INDECISION"})

        # Hammer/Shooting Star
        if len(closes) >= 2 and range_val > 0:
            lower_shadow = min(closes[-1], closes[-2]) - lows[-1]
            upper_shadow = highs[-1] - max(closes[-1], closes[-2])
            if lower_shadow > 2 * body and upper_shadow < body:
                patterns.append({"pattern": "HAMMER", "significance": "BULLISH_REVERSAL"})
            elif upper_shadow > 2 * body and lower_shadow < body:
                patterns.append({"pattern": "SHOOTING_STAR", "significance": "BEARISH_REVERSAL"})

        # Higher highs / Lower lows trend
        recent = closes[-5:]
        if all(recent[i] > recent[i-1] for i in range(1, len(recent))):
            patterns.append({"pattern": "HIGHER_HIGHS", "significance": "STRONG_UPTREND"})
        elif all(recent[i] < recent[i-1] for i in range(1, len(recent))):
            patterns.append({"pattern": "LOWER_LOWS", "significance": "STRONG_DOWNTREND"})

        return patterns

    def _determine_trend(self, closes) -> str:
        if len(closes) < 20:
            return "INSUFFICIENT_DATA"
        
        sma20 = np.mean(closes[-20:])
        sma5 = np.mean(closes[-5:])

        if sma5 > sma20 * 1.005:
            return "UPTREND"
        elif sma5 < sma20 * 0.995:
            return "DOWNTREND"
        return "SIDEWAYS"

    def _classify_momentum(self, rsi: float) -> str:
        if rsi > 70:
            return "OVERBOUGHT"
        elif rsi > 60:
            return "STRONG"
        elif rsi > 40:
            return "NEUTRAL"
        elif rsi > 30:
            return "WEAK"
        else:
            return "OVERSOLD"

    def _generate_reasoning(self, bias, score, indicators, patterns) -> str:
        rsi = indicators.get("rsi", 50)
        macd = indicators.get("macd", {})
        st = indicators.get("supertrend", {})

        reasoning = (
            f"Technical bias: {bias} (score: {score:.3f}). "
            f"RSI: {rsi} ({self._classify_momentum(rsi)}). "
            f"MACD: {macd.get('crossover', 'N/A')} (histogram: {macd.get('histogram', 0):.2f}). "
            f"SuperTrend: {st.get('trend', 'N/A')}. "
        )

        if patterns:
            pattern_str = ", ".join(p["pattern"] for p in patterns)
            reasoning += f"Patterns: {pattern_str}. "

        return reasoning
