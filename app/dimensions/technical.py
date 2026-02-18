"""Technical analysis dimension using yfinance."""
import asyncio
from functools import partial

import numpy as np
import yfinance as yf

from app.config import get_settings
from app.dimensions.base import BaseDimension
from app.dimensions.registry import DimensionRegistry
from app.models.schemas import DimensionResult, TechnicalIndicators


@DimensionRegistry.register
class TechnicalDimension(BaseDimension):
    """Technical indicators analysis dimension."""

    name = "technical"
    description = "Analyzes technical indicators (RSI, MACD, Moving Averages, Bollinger Bands)"
    default_weight = 0.35

    def __init__(self, weight: float | None = None):
        super().__init__(weight)
        self.settings = get_settings()

    async def analyze(self, ticker: str) -> DimensionResult:
        """Analyze technical indicators for a ticker."""
        loop = asyncio.get_event_loop()
        indicators = await loop.run_in_executor(None, partial(self._calculate_indicators, ticker))

        if indicators is None:
            return DimensionResult(
                name=self.name,
                score=0.0,
                weight=self.weight,
                details="Unable to fetch stock data",
                data={"indicators": {}},
            )

        # Calculate overall technical score
        score, signals = self._calculate_score(indicators)

        # Generate details string
        details = self._generate_details(indicators, signals)

        return DimensionResult(
            name=self.name,
            score=score,
            weight=self.weight,
            details=details,
            data={"indicators": indicators.model_dump()},
        )

    def _calculate_indicators(self, ticker: str) -> TechnicalIndicators | None:
        """Calculate technical indicators using yfinance."""
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period=f"{self.settings.technical_lookback_days}d")

            if hist.empty or len(hist) < 14:
                return None

            close = hist["Close"]
            current_price = float(close.iloc[-1])

            # RSI (14-period)
            delta = close.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            rsi = float(100 - (100 / (1 + rs.iloc[-1]))) if not np.isnan(rs.iloc[-1]) else None

            # Moving Averages
            sma_20 = float(close.rolling(window=20).mean().iloc[-1]) if len(close) >= 20 else None
            sma_50 = float(close.rolling(window=50).mean().iloc[-1]) if len(close) >= 50 else None

            # EMA
            ema_12 = float(close.ewm(span=12, adjust=False).mean().iloc[-1])
            ema_26 = float(close.ewm(span=26, adjust=False).mean().iloc[-1])

            # MACD
            macd = ema_12 - ema_26
            signal = close.ewm(span=9, adjust=False).mean().iloc[-1]
            macd_signal = float((close.ewm(span=12, adjust=False).mean() - close.ewm(span=26, adjust=False).mean()).ewm(span=9, adjust=False).mean().iloc[-1])
            macd_histogram = macd - macd_signal

            # Bollinger Bands (20-period, 2 std)
            if len(close) >= 20:
                sma = close.rolling(window=20).mean()
                std = close.rolling(window=20).std()
                bollinger_upper = float(sma.iloc[-1] + (2 * std.iloc[-1]))
                bollinger_middle = float(sma.iloc[-1])
                bollinger_lower = float(sma.iloc[-1] - (2 * std.iloc[-1]))
            else:
                bollinger_upper = bollinger_middle = bollinger_lower = None

            return TechnicalIndicators(
                rsi=rsi,
                macd=macd,
                macd_signal=macd_signal,
                macd_histogram=macd_histogram,
                sma_20=sma_20,
                sma_50=sma_50,
                ema_12=ema_12,
                ema_26=ema_26,
                bollinger_upper=bollinger_upper,
                bollinger_middle=bollinger_middle,
                bollinger_lower=bollinger_lower,
                current_price=current_price,
            )

        except Exception:
            return None

    def _calculate_score(self, indicators: TechnicalIndicators) -> tuple[float, dict]:
        """Calculate overall score from indicators."""
        signals = {}
        scores = []

        # RSI signal (-1 to 1)
        if indicators.rsi is not None:
            if indicators.rsi > 70:
                signals["rsi"] = "overbought"
                scores.append(-0.5)
            elif indicators.rsi < 30:
                signals["rsi"] = "oversold"
                scores.append(0.5)
            elif indicators.rsi > 50:
                signals["rsi"] = "bullish"
                scores.append(0.2)
            else:
                signals["rsi"] = "bearish"
                scores.append(-0.2)

        # MACD signal
        if indicators.macd is not None and indicators.macd_signal is not None:
            if indicators.macd > indicators.macd_signal:
                signals["macd"] = "bullish crossover"
                scores.append(0.5)
            else:
                signals["macd"] = "bearish crossover"
                scores.append(-0.5)

        # Price vs Moving Averages
        if indicators.current_price and indicators.sma_20:
            if indicators.current_price > indicators.sma_20:
                signals["sma_20"] = "above"
                scores.append(0.3)
            else:
                signals["sma_20"] = "below"
                scores.append(-0.3)

        if indicators.current_price and indicators.sma_50:
            if indicators.current_price > indicators.sma_50:
                signals["sma_50"] = "above"
                scores.append(0.3)
            else:
                signals["sma_50"] = "below"
                scores.append(-0.3)

        # Bollinger Bands
        if all([indicators.bollinger_upper, indicators.bollinger_lower, indicators.current_price]):
            if indicators.current_price > indicators.bollinger_upper:
                signals["bollinger"] = "above upper band"
                scores.append(-0.3)  # Potentially overbought
            elif indicators.current_price < indicators.bollinger_lower:
                signals["bollinger"] = "below lower band"
                scores.append(0.3)  # Potentially oversold
            else:
                signals["bollinger"] = "within bands"
                scores.append(0.0)

        # Calculate average score
        avg_score = sum(scores) / len(scores) if scores else 0.0

        # Clamp to [-1, 1]
        avg_score = max(-1.0, min(1.0, avg_score))

        return avg_score, signals

    def _generate_details(self, indicators: TechnicalIndicators, signals: dict) -> str:
        """Generate human-readable details string."""
        parts = []

        if indicators.rsi is not None:
            parts.append(f"RSI: {indicators.rsi:.1f} ({signals.get('rsi', 'N/A')})")

        if "macd" in signals:
            parts.append(f"MACD: {signals['macd']}")

        if indicators.sma_20:
            parts.append(f"SMA20: ${indicators.sma_20:.2f} (price {signals.get('sma_20', 'N/A')})")

        if "bollinger" in signals:
            parts.append(f"Bollinger: {signals['bollinger']}")

        return "; ".join(parts) if parts else "Insufficient data for analysis"
