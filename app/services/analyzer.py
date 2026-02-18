"""Main analysis orchestrator service."""
import asyncio
from datetime import datetime

from sqlalchemy.orm import Session

from app.db.models import AnalysisHistory
from app.dimensions.registry import DimensionRegistry, register_all_dimensions
from app.models.schemas import (
    AnalysisResponse,
    DimensionResult,
    Recommendation,
    Trend,
)
from app.services.sentiment import SentimentAnalyzer


class AnalysisService:
    """Orchestrates multi-dimensional stock analysis."""

    def __init__(self):
        register_all_dimensions()
        self.sentiment_analyzer = SentimentAnalyzer()

    async def analyze(
        self,
        ticker: str,
        dimension_names: list[str] | None = None,
        db: Session | None = None,
    ) -> AnalysisResponse:
        """
        Analyze a ticker using multiple dimensions.

        Args:
            ticker: Stock ticker symbol
            dimension_names: List of dimension names to use (defaults to all)
            db: Optional database session for persisting results

        Returns:
            AnalysisResponse with aggregated results
        """
        ticker = ticker.upper().strip()

        # Get requested dimensions or all available
        if dimension_names is None:
            dimension_names = DimensionRegistry.get_names()

        # Create dimension instances
        dimensions = DimensionRegistry.create_instances(dimension_names)

        if not dimensions:
            return self._create_error_response(ticker, "No valid dimensions selected")

        # Run all dimensions in parallel
        tasks = [dim.analyze(ticker) for dim in dimensions]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process results
        dimension_results = {}
        valid_results = []

        for dim, result in zip(dimensions, results):
            if isinstance(result, Exception):
                dimension_results[dim.name] = DimensionResult(
                    name=dim.name,
                    score=0.0,
                    weight=dim.weight,
                    details=f"Error: {str(result)}",
                    data={},
                )
            else:
                dimension_results[dim.name] = result
                valid_results.append(result)

        # Calculate overall score (weighted average)
        overall_score = self._calculate_overall_score(valid_results)

        # Determine recommendation and trend
        recommendation = Recommendation(self.sentiment_analyzer.score_to_recommendation(overall_score))
        trend = Trend(self.sentiment_analyzer.score_to_trend(overall_score))

        # Generate reasoning
        reasoning = self._generate_reasoning(dimension_results, overall_score, recommendation, trend)

        response = AnalysisResponse(
            ticker=ticker,
            overall_score=overall_score,
            recommendation=recommendation,
            trend=trend,
            reasoning=reasoning,
            dimensions=dimension_results,
            timestamp=datetime.utcnow(),
        )

        # Persist to database if session provided
        if db:
            self._save_to_history(db, response)

        return response

    async def analyze_batch(
        self,
        tickers: list[str],
        dimension_names: list[str] | None = None,
        db: Session | None = None,
    ) -> list[AnalysisResponse]:
        """Analyze multiple tickers."""
        tasks = [self.analyze(ticker, dimension_names, db) for ticker in tickers]
        return await asyncio.gather(*tasks)

    def _calculate_overall_score(self, results: list[DimensionResult]) -> float:
        """Calculate weighted average score from dimension results."""
        if not results:
            return 0.0

        total_weight = sum(r.weight for r in results)
        if total_weight == 0:
            return 0.0

        weighted_sum = sum(r.score * r.weight for r in results)
        return weighted_sum / total_weight

    def _generate_reasoning(
        self,
        dimension_results: dict[str, DimensionResult],
        overall_score: float,
        recommendation: Recommendation,
        trend: Trend,
    ) -> str:
        """Generate human-readable reasoning for the analysis."""
        parts = []

        # Overall summary
        if recommendation == Recommendation.BUY:
            parts.append("Overall analysis indicates a buying opportunity.")
        elif recommendation == Recommendation.SELL:
            parts.append("Overall analysis suggests considering selling.")
        else:
            parts.append("Overall analysis suggests holding current position.")

        # Dimension summaries
        for name, result in dimension_results.items():
            if result.score > 0.2:
                sentiment = "positive"
            elif result.score < -0.2:
                sentiment = "negative"
            else:
                sentiment = "neutral"

            parts.append(f"{name.title()} dimension shows {sentiment} signals: {result.details}")

        return " ".join(parts)

    def _create_error_response(self, ticker: str, error: str) -> AnalysisResponse:
        """Create an error response."""
        return AnalysisResponse(
            ticker=ticker,
            overall_score=0.0,
            recommendation=Recommendation.HOLD,
            trend=Trend.NEUTRAL,
            reasoning=f"Analysis failed: {error}",
            dimensions={},
            timestamp=datetime.utcnow(),
        )

    def _save_to_history(self, db: Session, response: AnalysisResponse):
        """Save analysis result to database."""
        history_entry = AnalysisHistory(
            ticker=response.ticker,
            overall_score=response.overall_score,
            recommendation=response.recommendation.value,
            trend=response.trend.value,
            reasoning=response.reasoning,
            dimensions_data={k: v.model_dump(mode='json') for k, v in response.dimensions.items()},
            timestamp=response.timestamp,
        )
        db.add(history_entry)
        db.commit()


# Global service instance
analysis_service = AnalysisService()
