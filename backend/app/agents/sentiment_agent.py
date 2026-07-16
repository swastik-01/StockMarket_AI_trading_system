"""
StockMarket AI - Sentiment Agent
Performs sentiment analysis on financial news using FinBERT + LLM hybrid approach.
"""

from datetime import datetime
from typing import Optional
from loguru import logger

from app.agents.base_agent import BaseAgent, AgentOutput
from app.core.config import settings


class SentimentAgent(BaseAgent):
    """
    Analyzes sentiment of financial news using a hybrid approach:
    1. FinBERT for rapid, domain-specific classification
    2. LLM (Gemini) for nuanced Indian market context understanding
    
    Produces sentiment scores from -1.0 (extreme bearish) to +1.0 (extreme bullish).
    """

    def __init__(self):
        super().__init__(
            name="SENTIMENT",
            description="Performs sentiment analysis on financial news"
        )
        self._finbert_pipeline = None

    def _get_finbert(self):
        """Lazy-load FinBERT model."""
        if self._finbert_pipeline is None:
            try:
                from transformers import pipeline
                self._finbert_pipeline = pipeline(
                    "text-classification",
                    model="ProsusAI/finbert",
                    top_k=None,
                )
                logger.info("📊 FinBERT model loaded successfully")
            except Exception as e:
                logger.warning(f"FinBERT load failed (using fallback): {e}")
        return self._finbert_pipeline

    async def execute(self, context: dict) -> AgentOutput:
        news_items = context.get("news_items", [])

        if not news_items:
            return AgentOutput(
                agent_name=self.name,
                action="sentiment_analysis",
                data={
                    "aggregate_sentiment": 0.0,
                    "sentiment_level": "NEUTRAL",
                    "items": [],
                },
                reasoning="No news items to analyze.",
                confidence=0.5,
            )

        # Analyze sentiment for each item
        analyzed = []
        for item in news_items[:30]:  # Limit to 30 for performance
            text = f"{item.get('title', '')}. {item.get('summary', '')}"
            score = await self._analyze_text(text)
            
            analyzed.append({
                **item,
                "sentiment_score": round(score, 4),
                "sentiment_level": self._score_to_level(score),
            })

        # Calculate aggregate sentiment
        scores = [a["sentiment_score"] for a in analyzed]
        
        # Weight high-impact news more heavily
        weighted_scores = []
        for a in analyzed:
            weight = 3.0 if a.get("impact") == "HIGH" else (1.5 if a.get("impact") == "MEDIUM" else 1.0)
            weighted_scores.append(a["sentiment_score"] * weight)

        total_weight = sum(
            3.0 if a.get("impact") == "HIGH" else (1.5 if a.get("impact") == "MEDIUM" else 1.0)
            for a in analyzed
        )
        aggregate = sum(weighted_scores) / total_weight if total_weight > 0 else 0.0

        return AgentOutput(
            agent_name=self.name,
            action="sentiment_analysis",
            data={
                "aggregate_sentiment": round(aggregate, 4),
                "sentiment_level": self._score_to_level(aggregate),
                "items": analyzed,
                "score_distribution": {
                    "bullish": sum(1 for s in scores if s > 0.2),
                    "neutral": sum(1 for s in scores if -0.2 <= s <= 0.2),
                    "bearish": sum(1 for s in scores if s < -0.2),
                },
                "trend": self._calculate_trend(analyzed),
            },
            reasoning=self._generate_reasoning(aggregate, analyzed),
            confidence=min(0.95, 0.6 + len(analyzed) * 0.01),
        )

    async def _analyze_text(self, text: str) -> float:
        """
        Analyze text sentiment using FinBERT with fallback to keyword-based analysis.
        Returns score from -1.0 to 1.0.
        """
        finbert = self._get_finbert()

        if finbert:
            try:
                results = finbert(text[:512])  # FinBERT max length
                if results and len(results) > 0:
                    scores = results[0] if isinstance(results[0], list) else results
                    score_map = {r["label"]: r["score"] for r in scores}

                    positive = score_map.get("positive", 0)
                    negative = score_map.get("negative", 0)
                    neutral = score_map.get("neutral", 0)

                    # Convert to -1 to 1 scale
                    return positive - negative
            except Exception as e:
                logger.warning(f"FinBERT analysis error: {e}")

        # Fallback: keyword-based sentiment
        return self._keyword_sentiment(text)

    def _keyword_sentiment(self, text: str) -> float:
        """Simple keyword-based sentiment as fallback."""
        text_lower = text.lower()

        positive_words = [
            "rally", "surge", "gain", "bullish", "positive", "growth",
            "profit", "breakout", "upgrade", "buy", "strong", "outperform",
            "recovery", "boost", "uptick", "record high", "all-time high",
        ]
        negative_words = [
            "crash", "fall", "decline", "bearish", "negative", "loss",
            "selloff", "downgrade", "sell", "weak", "underperform",
            "correction", "plunge", "slump", "concern", "fear", "risk",
        ]

        pos_count = sum(1 for w in positive_words if w in text_lower)
        neg_count = sum(1 for w in negative_words if w in text_lower)
        total = pos_count + neg_count

        if total == 0:
            return 0.0
        return (pos_count - neg_count) / total

    def _score_to_level(self, score: float) -> str:
        if score >= 0.5:
            return "EXTREME_BULLISH"
        elif score >= 0.2:
            return "BULLISH"
        elif score >= -0.2:
            return "NEUTRAL"
        elif score >= -0.5:
            return "BEARISH"
        else:
            return "EXTREME_BEARISH"

    def _calculate_trend(self, items: list[dict]) -> str:
        """Determine if sentiment is improving or deteriorating."""
        if len(items) < 4:
            return "INSUFFICIENT_DATA"
        
        mid = len(items) // 2
        first_half_avg = sum(i["sentiment_score"] for i in items[:mid]) / mid
        second_half_avg = sum(i["sentiment_score"] for i in items[mid:]) / (len(items) - mid)
        
        diff = second_half_avg - first_half_avg
        if diff > 0.1:
            return "IMPROVING"
        elif diff < -0.1:
            return "DETERIORATING"
        return "STABLE"

    def _generate_reasoning(self, aggregate: float, items: list[dict]) -> str:
        level = self._score_to_level(aggregate)
        high_impact = [i for i in items if i.get("impact") == "HIGH"]

        reasoning = f"Market sentiment: {level} (score: {aggregate:.3f}). "
        reasoning += f"Analyzed {len(items)} news items. "

        if high_impact:
            reasoning += f"Key drivers: "
            for item in high_impact[:3]:
                reasoning += f'"{item.get("title", "")}" ({item["sentiment_level"]}), '

        return reasoning.rstrip(", ")
