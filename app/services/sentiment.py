"""Sentiment analysis utilities."""
from textblob import TextBlob


class SentimentAnalyzer:
    """Sentiment analysis using TextBlob."""

    @staticmethod
    def analyze_text(text: str) -> tuple[float, str]:
        """
        Analyze sentiment of text.

        Args:
            text: Text to analyze

        Returns:
            Tuple of (score, label) where score is -1.0 to 1.0
            and label is "positive", "negative", or "neutral"
        """
        blob = TextBlob(text)
        polarity = blob.sentiment.polarity

        if polarity > 0.1:
            label = "positive"
        elif polarity < -0.1:
            label = "negative"
        else:
            label = "neutral"

        return polarity, label

    @staticmethod
    def aggregate_scores(scores: list[float], weights: list[float] | None = None) -> float:
        """
        Aggregate multiple sentiment scores.

        Args:
            scores: List of sentiment scores
            weights: Optional weights for each score

        Returns:
            Weighted average score
        """
        if not scores:
            return 0.0

        if weights is None:
            return sum(scores) / len(scores)

        if len(weights) != len(scores):
            raise ValueError("Weights must match number of scores")

        total_weight = sum(weights)
        if total_weight == 0:
            return 0.0

        weighted_sum = sum(s * w for s, w in zip(scores, weights))
        return weighted_sum / total_weight

    @staticmethod
    def score_to_recommendation(score: float) -> str:
        """
        Convert score to recommendation.

        Args:
            score: Sentiment score from -1.0 to 1.0

        Returns:
            "BUY", "SELL", or "HOLD"
        """
        if score > 0.2:
            return "BUY"
        elif score < -0.2:
            return "SELL"
        else:
            return "HOLD"

    @staticmethod
    def score_to_trend(score: float) -> str:
        """
        Convert score to trend.

        Args:
            score: Sentiment score from -1.0 to 1.0

        Returns:
            "BULLISH", "BEARISH", or "NEUTRAL"
        """
        if score > 0.1:
            return "BULLISH"
        elif score < -0.1:
            return "BEARISH"
        else:
            return "NEUTRAL"
