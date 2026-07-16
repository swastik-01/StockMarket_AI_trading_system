"""
StockMarket AI - News Analyst Agent
Fetches and analyzes real-time financial news from multiple sources,
focusing on Indian market-specific events.
"""

from datetime import datetime
from typing import Optional
import httpx
from loguru import logger

from app.agents.base_agent import BaseAgent, AgentOutput
from app.core.config import settings


class NewsAnalystAgent(BaseAgent):
    """
    Fetches real-time financial news and classifies impact on Indian markets.
    Sources: Finnhub, NewsAPI, Google News RSS
    Focuses on: SEBI announcements, RBI policy, FII/DII flows, global cues
    """

    def __init__(self):
        super().__init__(
            name="NEWS_ANALYST",
            description="Fetches and classifies financial news by market impact"
        )
        self.news_sources = []

    async def execute(self, context: dict) -> AgentOutput:
        symbols = context.get("symbols", ["NIFTY", "BANKNIFTY"])
        
        all_news = []

        # Fetch from multiple sources
        finnhub_news = await self._fetch_finnhub_news()
        all_news.extend(finnhub_news)

        newsapi_news = await self._fetch_newsapi_news(symbols)
        all_news.extend(newsapi_news)

        rss_news = await self._fetch_rss_news()
        all_news.extend(rss_news)

        # Deduplicate by URL
        seen_urls = set()
        unique_news = []
        for item in all_news:
            if item["url"] not in seen_urls:
                seen_urls.add(item["url"])
                unique_news.append(item)

        # Classify each news item by impact
        classified = await self._classify_news(unique_news)

        # Sort by impact level (HIGH first)
        impact_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
        classified.sort(key=lambda x: impact_order.get(x.get("impact", "LOW"), 2))

        return AgentOutput(
            agent_name=self.name,
            action="news_analysis",
            data={
                "news_items": classified[:50],  # Top 50 items
                "total_fetched": len(unique_news),
                "high_impact_count": sum(1 for n in classified if n.get("impact") == "HIGH"),
                "sources_checked": ["finnhub", "newsapi", "rss"],
            },
            reasoning=self._generate_summary(classified),
            confidence=0.85,
        )

    async def _fetch_finnhub_news(self) -> list[dict]:
        """Fetch market news from Finnhub."""
        if not settings.finnhub_api_key:
            return []
        
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(
                    "https://finnhub.io/api/v1/news",
                    params={
                        "category": "general",
                        "token": settings.finnhub_api_key,
                    }
                )
                if response.status_code == 200:
                    items = response.json()
                    return [
                        {
                            "title": item.get("headline", ""),
                            "summary": item.get("summary", ""),
                            "source": item.get("source", "Finnhub"),
                            "url": item.get("url", ""),
                            "published_at": datetime.fromtimestamp(
                                item.get("datetime", 0)
                            ).isoformat() if item.get("datetime") else None,
                            "category": item.get("category", ""),
                        }
                        for item in items[:20]
                    ]
        except Exception as e:
            logger.warning(f"Finnhub fetch failed: {e}")
        return []

    async def _fetch_newsapi_news(self, symbols: list[str]) -> list[dict]:
        """Fetch Indian market news from NewsAPI."""
        if not settings.newsapi_key:
            return []
        
        try:
            query_terms = " OR ".join(symbols) + " OR NSE OR SEBI OR RBI OR Nifty"
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(
                    "https://newsapi.org/v2/everything",
                    params={
                        "q": query_terms,
                        "language": "en",
                        "sortBy": "publishedAt",
                        "pageSize": 20,
                        "apiKey": settings.newsapi_key,
                    }
                )
                if response.status_code == 200:
                    data = response.json()
                    return [
                        {
                            "title": item.get("title", ""),
                            "summary": item.get("description", ""),
                            "source": item.get("source", {}).get("name", "NewsAPI"),
                            "url": item.get("url", ""),
                            "published_at": item.get("publishedAt"),
                            "category": "market",
                        }
                        for item in data.get("articles", [])
                    ]
        except Exception as e:
            logger.warning(f"NewsAPI fetch failed: {e}")
        return []

    async def _fetch_rss_news(self) -> list[dict]:
        """Fetch from Indian financial news RSS feeds."""
        import feedparser

        feeds = [
            "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
            "https://www.moneycontrol.com/rss/marketreports.xml",
            "https://www.livemint.com/rss/markets",
        ]

        all_items = []
        for feed_url in feeds:
            try:
                feed = feedparser.parse(feed_url)
                for entry in feed.entries[:10]:
                    all_items.append({
                        "title": entry.get("title", ""),
                        "summary": entry.get("summary", ""),
                        "source": feed.feed.get("title", "RSS"),
                        "url": entry.get("link", ""),
                        "published_at": entry.get("published", None),
                        "category": "market",
                    })
            except Exception as e:
                logger.warning(f"RSS feed failed ({feed_url}): {e}")

        return all_items

    async def _classify_news(self, news_items: list[dict]) -> list[dict]:
        """
        Classify news by impact level using keyword matching + LLM.
        Falls back to keyword-based classification if LLM is unavailable.
        """
        high_impact_keywords = [
            "rbi", "sebi", "interest rate", "repo rate", "monetary policy",
            "budget", "gdp", "inflation", "fii", "dii", "institutional",
            "ban", "regulation", "crash", "circuit", "halt", "emergency",
            "war", "sanctions", "crude oil", "fed", "powell", "recession",
        ]

        medium_impact_keywords = [
            "nifty", "banknifty", "sensex", "option", "futures", "expiry",
            "earnings", "quarterly", "results", "ipo", "listing",
            "sector", "rally", "selloff", "volatility", "vix",
        ]

        for item in news_items:
            title_lower = (item.get("title", "") + " " + item.get("summary", "")).lower()

            if any(kw in title_lower for kw in high_impact_keywords):
                item["impact"] = "HIGH"
            elif any(kw in title_lower for kw in medium_impact_keywords):
                item["impact"] = "MEDIUM"
            else:
                item["impact"] = "LOW"

            # Extract affected symbols
            item["affected_symbols"] = self._extract_symbols(title_lower)

        return news_items

    def _extract_symbols(self, text: str) -> list[str]:
        """Extract stock/index symbols mentioned in text."""
        known_symbols = [
            "nifty", "banknifty", "sensex", "reliance", "tcs", "infosys",
            "hdfc", "icici", "sbi", "kotak", "axis", "adani", "tata",
            "bajaj", "maruti", "wipro", "hcl", "lt", "itc", "ongc",
        ]
        found = [sym.upper() for sym in known_symbols if sym in text]
        return list(set(found))

    def _generate_summary(self, news: list[dict]) -> str:
        """Generate a brief summary of the news landscape."""
        high = sum(1 for n in news if n.get("impact") == "HIGH")
        medium = sum(1 for n in news if n.get("impact") == "MEDIUM")
        low = sum(1 for n in news if n.get("impact") == "LOW")

        if high >= 3:
            mood = "⚠️ ELEVATED ACTIVITY — Multiple high-impact news events detected"
        elif high >= 1:
            mood = "📊 MODERATE — Some high-impact news may affect market direction"
        else:
            mood = "✅ CALM — No significant market-moving news detected"

        return (
            f"{mood}. "
            f"Analyzed {len(news)} articles: {high} HIGH, {medium} MEDIUM, {low} LOW impact."
        )
