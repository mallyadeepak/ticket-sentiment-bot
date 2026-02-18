"""News sentiment dimension using Yahoo Finance RSS and NewsAPI fallback."""
import asyncio
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import quote

import httpx

from app.config import get_settings
from app.dimensions.base import BaseDimension
from app.dimensions.registry import DimensionRegistry
from app.models.schemas import DimensionResult, NewsArticle
from app.services.sentiment import SentimentAnalyzer


@DimensionRegistry.register
class NewsDimension(BaseDimension):
    """News sentiment analysis dimension."""

    name = "news"
    description = "Analyzes sentiment from recent news articles"
    default_weight = 0.4

    def __init__(self, weight: float | None = None):
        super().__init__(weight)
        self.settings = get_settings()
        self.sentiment_analyzer = SentimentAnalyzer()

    async def analyze(self, ticker: str) -> DimensionResult:
        """Analyze news sentiment for a ticker."""
        articles = await self._fetch_news(ticker)

        if not articles:
            return DimensionResult(
                name=self.name,
                score=0.0,
                weight=self.weight,
                details="No recent news articles found",
                data={"articles": [], "article_count": 0},
            )

        # Analyze sentiment for each article
        analyzed_articles = []
        scores = []

        for article in articles:
            score, label = self.sentiment_analyzer.analyze_text(article["title"])
            analyzed_articles.append(
                NewsArticle(
                    title=article["title"],
                    url=article.get("url", ""),
                    published=article.get("published"),
                    sentiment_score=score,
                    sentiment_label=label,
                )
            )
            scores.append(score)

        # Calculate aggregate score
        avg_score = self.sentiment_analyzer.aggregate_scores(scores)

        # Generate details
        positive_count = sum(1 for a in analyzed_articles if a.sentiment_label == "positive")
        negative_count = sum(1 for a in analyzed_articles if a.sentiment_label == "negative")
        neutral_count = sum(1 for a in analyzed_articles if a.sentiment_label == "neutral")

        details = (
            f"Analyzed {len(analyzed_articles)} articles: "
            f"{positive_count} positive, {negative_count} negative, {neutral_count} neutral"
        )

        return DimensionResult(
            name=self.name,
            score=avg_score,
            weight=self.weight,
            details=details,
            data={
                "articles": [a.model_dump() for a in analyzed_articles],
                "article_count": len(analyzed_articles),
                "positive_count": positive_count,
                "negative_count": negative_count,
                "neutral_count": neutral_count,
            },
        )

    async def _fetch_news(self, ticker: str) -> list[dict[str, Any]]:
        """Fetch news from Finnhub, with NewsAPI fallback."""
        articles = []

        if self.settings.finnhub_api_key:
            articles = await self._fetch_finnhub(ticker)

        if not articles and self.settings.news_api_key:
            articles = await self._fetch_newsapi(ticker)

        return articles

    async def _fetch_finnhub(self, ticker: str) -> list[dict[str, Any]]:
        """Fetch news from Finnhub API."""
        from_date = (
            datetime.utcnow() - timedelta(days=self.settings.news_lookback_days)
        ).strftime("%Y-%m-%d")
        to_date = datetime.utcnow().strftime("%Y-%m-%d")

        url = (
            f"https://finnhub.io/api/v1/company-news?"
            f"symbol={quote(ticker)}&from={from_date}&to={to_date}"
        )

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    url,
                    headers={"X-Finnhub-Token": self.settings.finnhub_api_key},
                )
                response.raise_for_status()
                data = response.json()

            articles = []
            for item in data[:10]:  # Limit to 10 most recent
                article = {
                    "title": item.get("headline", ""),
                    "url": item.get("url", ""),
                }
                if item.get("datetime"):
                    try:
                        article["published"] = datetime.fromtimestamp(item["datetime"])
                    except (ValueError, TypeError):
                        pass
                articles.append(article)

            return articles

        except Exception:
            return []

    async def _fetch_yahoo_rss(self, ticker: str) -> list[dict[str, Any]]:
        """Fetch news from Yahoo Finance RSS feed."""
        url = f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={quote(ticker)}&region=US&lang=en-US"

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url)
                response.raise_for_status()

            root = ET.fromstring(response.text)
            articles = []

            for item in root.findall(".//item"):
                title_elem = item.find("title")
                link_elem = item.find("link")
                pub_date_elem = item.find("pubDate")

                if title_elem is not None and title_elem.text:
                    article = {
                        "title": title_elem.text,
                        "url": link_elem.text if link_elem is not None else "",
                    }

                    if pub_date_elem is not None and pub_date_elem.text:
                        try:
                            article["published"] = datetime.strptime(
                                pub_date_elem.text, "%a, %d %b %Y %H:%M:%S %z"
                            )
                        except ValueError:
                            pass

                    articles.append(article)

            return articles[:10]  # Limit to 10 most recent

        except Exception:
            return []

    async def _fetch_newsapi(self, ticker: str) -> list[dict[str, Any]]:
        """Fetch news from NewsAPI as fallback."""
        if not self.settings.news_api_key:
            return []

        from_date = (
            datetime.utcnow() - timedelta(days=self.settings.news_lookback_days)
        ).strftime("%Y-%m-%d")

        url = (
            f"https://newsapi.org/v2/everything?"
            f"q={quote(ticker)}&from={from_date}&sortBy=publishedAt"
            f"&apiKey={self.settings.news_api_key}&pageSize=10"
        )

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()

            articles = []
            for item in data.get("articles", []):
                article = {
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                }
                if item.get("publishedAt"):
                    try:
                        article["published"] = datetime.fromisoformat(
                            item["publishedAt"].replace("Z", "+00:00")
                        )
                    except ValueError:
                        pass
                articles.append(article)

            return articles

        except Exception:
            return []
