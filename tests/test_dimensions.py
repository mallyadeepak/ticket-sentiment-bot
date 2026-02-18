"""Tests for dimension plugins."""
import pytest

from app.dimensions.base import BaseDimension
from app.dimensions.registry import DimensionRegistry, register_all_dimensions
from app.services.sentiment import SentimentAnalyzer


class TestSentimentAnalyzer:
    """Tests for SentimentAnalyzer."""

    def test_analyze_positive_text(self):
        analyzer = SentimentAnalyzer()
        score, label = analyzer.analyze_text("This is great news! Amazing performance!")
        assert score > 0
        assert label == "positive"

    def test_analyze_negative_text(self):
        analyzer = SentimentAnalyzer()
        score, label = analyzer.analyze_text("Terrible results. Stock crashed badly.")
        assert score < 0
        assert label == "negative"

    def test_analyze_neutral_text(self):
        analyzer = SentimentAnalyzer()
        score, label = analyzer.analyze_text("The company released quarterly earnings.")
        assert -0.1 <= score <= 0.1
        assert label == "neutral"

    def test_aggregate_scores(self):
        analyzer = SentimentAnalyzer()
        scores = [0.5, 0.3, -0.2]
        result = analyzer.aggregate_scores(scores)
        assert result == pytest.approx(0.2, rel=0.01)

    def test_aggregate_scores_with_weights(self):
        analyzer = SentimentAnalyzer()
        scores = [0.5, -0.5]
        weights = [0.8, 0.2]
        result = analyzer.aggregate_scores(scores, weights)
        assert result == pytest.approx(0.3, rel=0.01)

    def test_score_to_recommendation(self):
        analyzer = SentimentAnalyzer()
        assert analyzer.score_to_recommendation(0.5) == "BUY"
        assert analyzer.score_to_recommendation(-0.5) == "SELL"
        assert analyzer.score_to_recommendation(0.0) == "HOLD"


class TestDimensionRegistry:
    """Tests for DimensionRegistry."""

    def test_register_all_dimensions(self):
        register_all_dimensions()
        names = DimensionRegistry.get_names()
        assert "news" in names
        assert "technical" in names
        assert "volume" in names

    def test_get_dimension(self):
        register_all_dimensions()
        news_dim = DimensionRegistry.get("news")
        assert news_dim is not None
        assert issubclass(news_dim, BaseDimension)

    def test_create_instance(self):
        register_all_dimensions()
        instance = DimensionRegistry.create_instance("news")
        assert instance is not None
        assert instance.name == "news"

    def test_create_instance_with_custom_weight(self):
        register_all_dimensions()
        instance = DimensionRegistry.create_instance("news", weight=0.5)
        assert instance.weight == 0.5

    def test_create_instances(self):
        register_all_dimensions()
        instances = DimensionRegistry.create_instances(["news", "technical"])
        assert len(instances) == 2


@pytest.mark.asyncio
class TestDimensions:
    """Integration tests for dimensions (requires network)."""

    async def test_news_dimension_analyze(self):
        """Test news dimension with real ticker."""
        register_all_dimensions()
        instance = DimensionRegistry.create_instance("news")
        result = await instance.analyze("AAPL")
        assert result.name == "news"
        assert -1.0 <= result.score <= 1.0

    async def test_technical_dimension_analyze(self):
        """Test technical dimension with real ticker."""
        register_all_dimensions()
        instance = DimensionRegistry.create_instance("technical")
        result = await instance.analyze("AAPL")
        assert result.name == "technical"
        assert -1.0 <= result.score <= 1.0

    async def test_volume_dimension_analyze(self):
        """Test volume dimension with real ticker."""
        register_all_dimensions()
        instance = DimensionRegistry.create_instance("volume")
        result = await instance.analyze("AAPL")
        assert result.name == "volume"
        assert -1.0 <= result.score <= 1.0
