"""Options flow analysis dimension using yfinance."""
import asyncio
from functools import partial

import numpy as np
import yfinance as yf

from app.config import get_settings
from app.dimensions.base import BaseDimension
from app.dimensions.registry import DimensionRegistry
from app.models.schemas import DimensionResult, OptionsIndicators


@DimensionRegistry.register
class OptionsDimension(BaseDimension):
    """Options flow analysis dimension."""

    name = "options"
    description = "Analyzes options flow (put/call ratios, implied volatility, unusual activity)"
    default_weight = 0.15

    def __init__(self, weight: float | None = None):
        super().__init__(weight)
        self.settings = get_settings()

    async def analyze(self, ticker: str) -> DimensionResult:
        """Analyze options flow for a ticker."""
        loop = asyncio.get_event_loop()
        indicators = await loop.run_in_executor(None, partial(self._calculate_options_metrics, ticker))

        if indicators is None:
            return DimensionResult(
                name=self.name,
                score=0.0,
                weight=self.weight,
                details="Unable to fetch options data",
                data={"indicators": {}},
            )

        # Calculate overall options score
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

    def _calculate_options_metrics(self, ticker: str) -> OptionsIndicators | None:
        """Calculate options metrics using yfinance."""
        try:
            stock = yf.Ticker(ticker)

            # Get options expiration dates
            expirations = stock.options
            if not expirations:
                return None

            total_call_volume = 0
            total_put_volume = 0
            total_call_oi = 0
            total_put_oi = 0
            implied_vols = []

            # Analyze near-term and mid-term options (first 3 expirations)
            near_term_call_vol = 0
            near_term_put_vol = 0

            for i, exp in enumerate(expirations[:3]):
                try:
                    opt = stock.option_chain(exp)

                    # Aggregate volumes and open interest
                    call_vol = int(opt.calls["volume"].sum()) if "volume" in opt.calls else 0
                    put_vol = int(opt.puts["volume"].sum()) if "volume" in opt.puts else 0
                    call_oi = int(opt.calls["openInterest"].sum()) if "openInterest" in opt.calls else 0
                    put_oi = int(opt.puts["openInterest"].sum()) if "openInterest" in opt.puts else 0

                    total_call_volume += call_vol
                    total_put_volume += put_vol
                    total_call_oi += call_oi
                    total_put_oi += put_oi

                    # Track near-term (first expiration) for sentiment
                    if i == 0:
                        near_term_call_vol = call_vol
                        near_term_put_vol = put_vol

                    # Collect implied volatility (use at-the-money options)
                    if "impliedVolatility" in opt.calls:
                        ivs = opt.calls["impliedVolatility"].dropna()
                        if len(ivs) > 0:
                            implied_vols.extend(ivs.tolist())
                    if "impliedVolatility" in opt.puts:
                        ivs = opt.puts["impliedVolatility"].dropna()
                        if len(ivs) > 0:
                            implied_vols.extend(ivs.tolist())

                except Exception:
                    continue

            if total_call_volume == 0 and total_put_volume == 0:
                return None

            # Calculate put/call ratios
            put_call_ratio_volume = total_put_volume / total_call_volume if total_call_volume > 0 else None
            put_call_ratio_oi = total_put_oi / total_call_oi if total_call_oi > 0 else None

            # Calculate average implied volatility
            implied_volatility = float(np.mean(implied_vols)) if implied_vols else None

            # Calculate historical volatility (20-day)
            hist = stock.history(period="5d", interval="1m")
            historical_volatility = None
            if not hist.empty and len(hist) >= 20:
                returns = np.log(hist["Close"] / hist["Close"].shift(1)).dropna()
                historical_volatility = float(returns.std() * np.sqrt(252))

            # IV/HV ratio
            iv_hv_ratio = None
            if implied_volatility and historical_volatility and historical_volatility > 0:
                iv_hv_ratio = implied_volatility / historical_volatility

            # Near-term sentiment
            near_term_sentiment = "neutral"
            if near_term_call_vol > 0 or near_term_put_vol > 0:
                near_term_ratio = near_term_put_vol / near_term_call_vol if near_term_call_vol > 0 else 2.0
                if near_term_ratio > 1.2:
                    near_term_sentiment = "bearish"
                elif near_term_ratio < 0.8:
                    near_term_sentiment = "bullish"

            # Detect unusual activity (volume significantly higher than open interest)
            unusual_activity = "normal"
            if total_call_oi > 0 and total_put_oi > 0:
                call_vol_oi_ratio = total_call_volume / total_call_oi
                put_vol_oi_ratio = total_put_volume / total_put_oi

                if call_vol_oi_ratio > 0.5:
                    unusual_activity = "unusual call buying"
                elif put_vol_oi_ratio > 0.5:
                    unusual_activity = "unusual put buying"
                elif call_vol_oi_ratio > 0.3 or put_vol_oi_ratio > 0.3:
                    unusual_activity = "elevated activity"

            return OptionsIndicators(
                put_call_ratio_volume=put_call_ratio_volume,
                put_call_ratio_oi=put_call_ratio_oi,
                total_call_volume=total_call_volume,
                total_put_volume=total_put_volume,
                total_call_oi=total_call_oi,
                total_put_oi=total_put_oi,
                implied_volatility=implied_volatility,
                historical_volatility=historical_volatility,
                iv_hv_ratio=iv_hv_ratio,
                near_term_sentiment=near_term_sentiment,
                unusual_activity=unusual_activity,
            )

        except Exception:
            return None

    def _calculate_score(self, indicators: OptionsIndicators) -> tuple[float, dict]:
        """Calculate overall score from options indicators."""
        analysis = {}
        scores = []

        # Put/Call ratio signal (volume-based)
        if indicators.put_call_ratio_volume is not None:
            pcr = indicators.put_call_ratio_volume
            if pcr > 1.0:
                analysis["pcr_signal"] = "bearish (high put/call ratio)"
                scores.append(-0.5)
            elif pcr < 0.7:
                analysis["pcr_signal"] = "bullish (low put/call ratio)"
                scores.append(0.5)
            elif pcr < 0.85:
                analysis["pcr_signal"] = "slightly bullish"
                scores.append(0.2)
            elif pcr > 0.9:
                analysis["pcr_signal"] = "slightly bearish"
                scores.append(-0.2)
            else:
                analysis["pcr_signal"] = "neutral"
                scores.append(0.0)

        # IV/HV ratio signal
        if indicators.iv_hv_ratio is not None:
            ratio = indicators.iv_hv_ratio
            if ratio > 1.5:
                analysis["iv_signal"] = "high uncertainty (IV >> HV)"
                scores.append(-0.3)  # High IV often precedes moves, but uncertainty is slightly bearish
            elif ratio > 1.2:
                analysis["iv_signal"] = "elevated implied volatility"
                scores.append(-0.1)
            elif ratio < 0.8:
                analysis["iv_signal"] = "low implied volatility (complacency)"
                scores.append(0.1)
            else:
                analysis["iv_signal"] = "normal volatility expectations"
                scores.append(0.0)

        # Near-term sentiment
        if indicators.near_term_sentiment:
            if indicators.near_term_sentiment == "bullish":
                analysis["near_term"] = "bullish near-term options flow"
                scores.append(0.4)
            elif indicators.near_term_sentiment == "bearish":
                analysis["near_term"] = "bearish near-term options flow"
                scores.append(-0.4)
            else:
                analysis["near_term"] = "neutral near-term sentiment"
                scores.append(0.0)

        # Unusual activity signal
        if indicators.unusual_activity:
            if indicators.unusual_activity == "unusual call buying":
                analysis["unusual"] = "unusual call buying detected"
                scores.append(0.5)
            elif indicators.unusual_activity == "unusual put buying":
                analysis["unusual"] = "unusual put buying detected"
                scores.append(-0.5)
            elif indicators.unusual_activity == "elevated activity":
                analysis["unusual"] = "elevated options activity"
                scores.append(0.1)
            else:
                analysis["unusual"] = "normal activity levels"
                scores.append(0.0)

        # Calculate average score
        avg_score = sum(scores) / len(scores) if scores else 0.0

        # Clamp to [-1, 1]
        avg_score = max(-1.0, min(1.0, avg_score))

        return avg_score, analysis

    def _generate_details(self, indicators: OptionsIndicators, analysis: dict) -> str:
        """Generate human-readable details string."""
        parts = []

        if indicators.put_call_ratio_volume is not None:
            parts.append(f"P/C ratio: {indicators.put_call_ratio_volume:.2f}")

        if indicators.implied_volatility is not None:
            parts.append(f"IV: {indicators.implied_volatility * 100:.1f}%")

        if indicators.iv_hv_ratio is not None:
            parts.append(f"IV/HV: {indicators.iv_hv_ratio:.2f}")

        if indicators.near_term_sentiment:
            parts.append(f"Near-term: {indicators.near_term_sentiment}")

        if indicators.unusual_activity and indicators.unusual_activity != "normal":
            parts.append(f"Activity: {indicators.unusual_activity}")

        return "; ".join(parts) if parts else "Insufficient options data"
