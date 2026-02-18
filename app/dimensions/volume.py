"""Volume analysis dimension using yfinance."""
import asyncio
from functools import partial

import numpy as np
import yfinance as yf

from app.config import get_settings
from app.dimensions.base import BaseDimension
from app.dimensions.registry import DimensionRegistry
from app.models.schemas import DimensionResult, VolumeIndicators


@DimensionRegistry.register
class VolumeDimension(BaseDimension):
    """Volume analysis dimension."""

    name = "volume"
    description = "Analyzes trading volume patterns and price-volume relationships"
    default_weight = 0.25

    def __init__(self, weight: float | None = None):
        super().__init__(weight)
        self.settings = get_settings()

    async def analyze(self, ticker: str) -> DimensionResult:
        """Analyze volume patterns for a ticker."""
        loop = asyncio.get_event_loop()
        indicators = await loop.run_in_executor(None, partial(self._calculate_volume_metrics, ticker))

        if indicators is None:
            return DimensionResult(
                name=self.name,
                score=0.0,
                weight=self.weight,
                details="Unable to fetch volume data",
                data={"indicators": {}},
            )

        # Calculate overall volume score
        score, analysis = self._calculate_score(indicators)

        # Generate details string
        details = self._generate_details(indicators, analysis)

        return DimensionResult(
            name=self.name,
            score=score,
            weight=self.weight,
            details=details,
            data={"indicators": indicators.model_dump(), "analysis": analysis},
        )

    def _calculate_volume_metrics(self, ticker: str) -> VolumeIndicators | None:
        """Calculate volume metrics using yfinance."""
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period=f"{self.settings.technical_lookback_days}d")

            if hist.empty or len(hist) < 5:
                return None

            volume = hist["Volume"]
            close = hist["Close"]

            current_volume = int(volume.iloc[-1])
            average_volume = int(volume.rolling(window=20).mean().iloc[-1]) if len(volume) >= 20 else int(volume.mean())

            # Volume ratio (current vs average)
            volume_ratio = current_volume / average_volume if average_volume > 0 else 1.0

            # Volume trend (compare recent 5-day avg vs 20-day avg)
            if len(volume) >= 20:
                recent_avg = volume.tail(5).mean()
                longer_avg = volume.tail(20).mean()
                if recent_avg > longer_avg * 1.2:
                    volume_trend = "increasing"
                elif recent_avg < longer_avg * 0.8:
                    volume_trend = "decreasing"
                else:
                    volume_trend = "stable"
            else:
                volume_trend = "insufficient data"

            # Price-volume divergence
            price_volume_divergence = self._detect_divergence(close, volume)

            return VolumeIndicators(
                current_volume=current_volume,
                average_volume=average_volume,
                volume_ratio=volume_ratio,
                volume_trend=volume_trend,
                price_volume_divergence=price_volume_divergence,
            )

        except Exception:
            return None

    def _detect_divergence(self, close, volume) -> str:
        """Detect price-volume divergence."""
        if len(close) < 5:
            return "insufficient data"

        # Compare last 5 days
        recent_close = close.tail(5)
        recent_volume = volume.tail(5)

        price_change = (recent_close.iloc[-1] - recent_close.iloc[0]) / recent_close.iloc[0]
        volume_change = (recent_volume.iloc[-1] - recent_volume.iloc[0]) / recent_volume.iloc[0] if recent_volume.iloc[0] > 0 else 0

        # Bullish divergence: price down but volume increasing (potential reversal)
        if price_change < -0.02 and volume_change > 0.2:
            return "bullish divergence"

        # Bearish divergence: price up but volume decreasing (weakening trend)
        if price_change > 0.02 and volume_change < -0.2:
            return "bearish divergence"

        # Confirmation: price and volume moving together
        if price_change > 0.02 and volume_change > 0.2:
            return "bullish confirmation"

        if price_change < -0.02 and volume_change < -0.2:
            return "bearish confirmation"

        return "neutral"

    def _calculate_score(self, indicators: VolumeIndicators) -> tuple[float, dict]:
        """Calculate overall score from volume indicators."""
        analysis = {}
        scores = []

        # Volume ratio signal
        if indicators.volume_ratio is not None:
            if indicators.volume_ratio > 2.0:
                analysis["volume_spike"] = "significant spike (>2x average)"
                # High volume can be bullish or bearish depending on context
                scores.append(0.2)  # Slight positive as it indicates interest
            elif indicators.volume_ratio > 1.5:
                analysis["volume_spike"] = "elevated (1.5-2x average)"
                scores.append(0.1)
            elif indicators.volume_ratio < 0.5:
                analysis["volume_spike"] = "low (<0.5x average)"
                scores.append(-0.1)  # Low interest
            else:
                analysis["volume_spike"] = "normal"
                scores.append(0.0)

        # Volume trend signal
        if indicators.volume_trend:
            if indicators.volume_trend == "increasing":
                analysis["trend_signal"] = "increasing interest"
                scores.append(0.3)
            elif indicators.volume_trend == "decreasing":
                analysis["trend_signal"] = "decreasing interest"
                scores.append(-0.2)
            else:
                analysis["trend_signal"] = "stable"
                scores.append(0.0)

        # Price-volume divergence signal
        if indicators.price_volume_divergence:
            divergence = indicators.price_volume_divergence
            if divergence == "bullish divergence":
                analysis["divergence_signal"] = "potential bullish reversal"
                scores.append(0.5)
            elif divergence == "bearish divergence":
                analysis["divergence_signal"] = "potential trend weakness"
                scores.append(-0.4)
            elif divergence == "bullish confirmation":
                analysis["divergence_signal"] = "bullish trend confirmed"
                scores.append(0.4)
            elif divergence == "bearish confirmation":
                analysis["divergence_signal"] = "bearish trend confirmed"
                scores.append(-0.3)
            else:
                analysis["divergence_signal"] = "no clear signal"
                scores.append(0.0)

        # Calculate average score
        avg_score = sum(scores) / len(scores) if scores else 0.0

        # Clamp to [-1, 1]
        avg_score = max(-1.0, min(1.0, avg_score))

        return avg_score, analysis

    def _generate_details(self, indicators: VolumeIndicators, analysis: dict) -> str:
        """Generate human-readable details string."""
        parts = []

        if indicators.volume_ratio is not None:
            parts.append(f"Volume ratio: {indicators.volume_ratio:.2f}x average")

        if indicators.volume_trend:
            parts.append(f"Trend: {indicators.volume_trend}")

        if indicators.price_volume_divergence:
            parts.append(f"Signal: {indicators.price_volume_divergence}")

        return "; ".join(parts) if parts else "Insufficient data for analysis"
