"""Insider trading analysis dimension using Finnhub API."""
from datetime import datetime, timedelta

import httpx

from app.config import get_settings
from app.dimensions.base import BaseDimension
from app.dimensions.registry import DimensionRegistry
from app.models.schemas import DimensionResult, InsiderIndicators, InsiderTransaction


@DimensionRegistry.register
class InsiderDimension(BaseDimension):
    """Insider trading analysis dimension."""

    name = "insider"
    description = "Analyzes insider trading activity (SEC Form 4 filings)"
    default_weight = 0.15

    # C-suite titles that get higher weight
    C_SUITE_TITLES = {"ceo", "cfo", "coo", "president", "chairman", "chief"}

    def __init__(self, weight: float | None = None):
        super().__init__(weight)
        self.settings = get_settings()

    async def analyze(self, ticker: str) -> DimensionResult:
        """Analyze insider trading activity for a ticker."""
        if not self.settings.finnhub_api_key:
            return DimensionResult(
                name=self.name,
                score=0.0,
                weight=self.weight,
                details="Finnhub API key required for insider trading data",
                data={"indicators": {}},
            )

        indicators = await self._fetch_insider_transactions(ticker)

        if indicators is None:
            return DimensionResult(
                name=self.name,
                score=0.0,
                weight=self.weight,
                details="Unable to fetch insider trading data",
                data={"indicators": {}},
            )

        # Calculate overall insider score
        score, analysis = self._calculate_score(indicators)

        # Generate details string
        details = self._generate_details(indicators, analysis)

        return DimensionResult(
            name=self.name,
            score=score,
            weight=self.weight,
            details=details,
            data={
                "indicators": indicators.model_dump(),
                "analysis": analysis,
            },
        )

    async def _fetch_insider_transactions(self, ticker: str) -> InsiderIndicators | None:
        """Fetch insider transactions from Finnhub API."""
        url = f"https://finnhub.io/api/v1/stock/insider-transactions?symbol={ticker}"

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    url,
                    headers={"X-Finnhub-Token": self.settings.finnhub_api_key},
                )
                response.raise_for_status()
                data = response.json()

            transactions_data = data.get("data", [])
            if not transactions_data:
                return InsiderIndicators()

            # Filter to last 90 days
            cutoff_date = datetime.utcnow() - timedelta(days=90)
            transactions = []
            total_buys = 0
            total_sells = 0
            buy_value = 0.0
            sell_value = 0.0
            c_suite_buys = 0
            c_suite_sells = 0
            unique_buyers = set()

            for item in transactions_data:
                # Parse transaction date
                trans_date_str = item.get("transactionDate")
                trans_date = None
                if trans_date_str:
                    try:
                        trans_date = datetime.strptime(trans_date_str, "%Y-%m-%d")
                    except ValueError:
                        continue

                    # Skip if older than 90 days
                    if trans_date < cutoff_date:
                        continue

                # Determine transaction type based on change
                change = item.get("change", 0)
                if change == 0:
                    continue

                transaction_type = "buy" if change > 0 else "sell"
                shares = abs(change)

                # Get transaction value
                # Finnhub provides transactionPrice for SEC filings
                price = item.get("transactionPrice", 0)
                value = shares * price if price else 0

                name = item.get("name", "Unknown")
                title = item.get("filingTitle", "")

                # Check if C-suite
                is_c_suite = any(t in title.lower() for t in self.C_SUITE_TITLES)

                transactions.append(
                    InsiderTransaction(
                        name=name,
                        title=title,
                        transaction_type=transaction_type,
                        shares=shares,
                        price=price if price else None,
                        value=value if value else None,
                        transaction_date=trans_date,
                    )
                )

                if transaction_type == "buy":
                    total_buys += shares
                    buy_value += value
                    unique_buyers.add(name)
                    if is_c_suite:
                        c_suite_buys += 1
                else:
                    total_sells += shares
                    sell_value += value
                    if is_c_suite:
                        c_suite_sells += 1

            # Determine C-suite activity
            c_suite_activity = None
            if c_suite_buys > 0 and c_suite_sells == 0:
                c_suite_activity = "net buying"
            elif c_suite_sells > 0 and c_suite_buys == 0:
                c_suite_activity = "net selling"
            elif c_suite_buys > c_suite_sells:
                c_suite_activity = "more buying"
            elif c_suite_sells > c_suite_buys:
                c_suite_activity = "more selling"
            elif c_suite_buys > 0 or c_suite_sells > 0:
                c_suite_activity = "mixed"

            # Detect cluster buying (3+ unique buyers)
            cluster_buying = len(unique_buyers) >= 3

            return InsiderIndicators(
                transactions=transactions[:20],  # Limit to 20 most recent
                total_buys=total_buys,
                total_sells=total_sells,
                net_shares=total_buys - total_sells,
                buy_value=buy_value,
                sell_value=sell_value,
                net_value=buy_value - sell_value,
                c_suite_activity=c_suite_activity,
                cluster_buying=cluster_buying,
            )

        except Exception:
            return None

    def _calculate_score(self, indicators: InsiderIndicators) -> tuple[float, dict]:
        """Calculate overall score from insider indicators."""
        analysis = {}
        scores = []

        # Net shares signal
        if indicators.total_buys > 0 or indicators.total_sells > 0:
            total_activity = indicators.total_buys + indicators.total_sells
            if total_activity > 0:
                buy_ratio = indicators.total_buys / total_activity
                if buy_ratio > 0.7:
                    analysis["net_activity"] = "strong net buying"
                    scores.append(0.7)
                elif buy_ratio > 0.5:
                    analysis["net_activity"] = "slight net buying"
                    scores.append(0.3)
                elif buy_ratio < 0.3:
                    analysis["net_activity"] = "strong net selling"
                    scores.append(-0.7)
                elif buy_ratio < 0.5:
                    analysis["net_activity"] = "slight net selling"
                    scores.append(-0.3)
                else:
                    analysis["net_activity"] = "balanced activity"
                    scores.append(0.0)

        # Value-weighted signal
        if indicators.buy_value > 0 or indicators.sell_value > 0:
            net_value = indicators.net_value
            total_value = indicators.buy_value + indicators.sell_value

            if total_value > 0:
                value_ratio = net_value / total_value
                if value_ratio > 0.5:
                    analysis["value_signal"] = "large dollar buying"
                    scores.append(0.5)
                elif value_ratio > 0.2:
                    analysis["value_signal"] = "moderate dollar buying"
                    scores.append(0.3)
                elif value_ratio < -0.5:
                    analysis["value_signal"] = "large dollar selling"
                    scores.append(-0.5)
                elif value_ratio < -0.2:
                    analysis["value_signal"] = "moderate dollar selling"
                    scores.append(-0.3)
                else:
                    analysis["value_signal"] = "balanced dollar flow"
                    scores.append(0.0)

        # C-suite activity signal (weighted higher)
        if indicators.c_suite_activity:
            if indicators.c_suite_activity == "net buying":
                analysis["c_suite"] = "C-suite net buying (strong signal)"
                scores.append(0.6)
            elif indicators.c_suite_activity == "more buying":
                analysis["c_suite"] = "C-suite leaning buying"
                scores.append(0.3)
            elif indicators.c_suite_activity == "net selling":
                analysis["c_suite"] = "C-suite net selling"
                scores.append(-0.4)
            elif indicators.c_suite_activity == "more selling":
                analysis["c_suite"] = "C-suite leaning selling"
                scores.append(-0.2)
            else:
                analysis["c_suite"] = "mixed C-suite activity"
                scores.append(0.0)

        # Cluster buying signal
        if indicators.cluster_buying:
            analysis["cluster"] = "cluster buying detected (3+ insiders)"
            scores.append(0.4)

        # If no transactions, neutral score
        if not scores:
            analysis["no_data"] = "no recent insider activity"
            return 0.0, analysis

        # Calculate weighted average score
        avg_score = sum(scores) / len(scores)

        # Clamp to [-1, 1]
        avg_score = max(-1.0, min(1.0, avg_score))

        return avg_score, analysis

    def _generate_details(self, indicators: InsiderIndicators, analysis: dict) -> str:
        """Generate human-readable details string."""
        parts = []

        if indicators.total_buys > 0 or indicators.total_sells > 0:
            parts.append(f"Buys: {indicators.total_buys:,} shares, Sells: {indicators.total_sells:,} shares")

        if indicators.buy_value > 0 or indicators.sell_value > 0:
            net_val = indicators.net_value
            direction = "inflow" if net_val >= 0 else "outflow"
            parts.append(f"Net ${abs(net_val):,.0f} {direction}")

        if indicators.c_suite_activity:
            parts.append(f"C-suite: {indicators.c_suite_activity}")

        if indicators.cluster_buying:
            parts.append("Cluster buying detected")

        if not parts:
            return "No recent insider transactions"

        return "; ".join(parts)
