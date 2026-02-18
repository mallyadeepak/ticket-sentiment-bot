"""Pydantic models for request/response schemas."""
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class Recommendation(str, Enum):
    """Stock recommendation types."""

    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class Trend(str, Enum):
    """Market trend types."""

    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    NEUTRAL = "NEUTRAL"


class NewsArticle(BaseModel):
    """News article model."""

    title: str
    url: str
    published: Optional[datetime] = None
    sentiment_score: float = Field(ge=-1.0, le=1.0)
    sentiment_label: str


class TechnicalIndicators(BaseModel):
    """Technical analysis indicators."""

    rsi: Optional[float] = Field(None, ge=0, le=100)
    macd: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_histogram: Optional[float] = None
    sma_20: Optional[float] = None
    sma_50: Optional[float] = None
    ema_12: Optional[float] = None
    ema_26: Optional[float] = None
    bollinger_upper: Optional[float] = None
    bollinger_middle: Optional[float] = None
    bollinger_lower: Optional[float] = None
    current_price: Optional[float] = None


class VolumeIndicators(BaseModel):
    """Volume analysis indicators."""

    current_volume: Optional[int] = None
    average_volume: Optional[int] = None
    volume_ratio: Optional[float] = None
    volume_trend: Optional[str] = None
    price_volume_divergence: Optional[str] = None


class OptionsIndicators(BaseModel):
    """Options flow analysis indicators."""

    put_call_ratio_volume: Optional[float] = None
    put_call_ratio_oi: Optional[float] = None
    total_call_volume: Optional[int] = None
    total_put_volume: Optional[int] = None
    total_call_oi: Optional[int] = None
    total_put_oi: Optional[int] = None
    implied_volatility: Optional[float] = None
    historical_volatility: Optional[float] = None
    iv_hv_ratio: Optional[float] = None
    near_term_sentiment: Optional[str] = None
    unusual_activity: Optional[str] = None


class InsiderTransaction(BaseModel):
    """Individual insider transaction."""

    name: str
    title: Optional[str] = None
    transaction_type: str  # "buy" or "sell"
    shares: int
    price: Optional[float] = None
    value: Optional[float] = None
    transaction_date: Optional[datetime] = None


class InsiderIndicators(BaseModel):
    """Insider trading analysis indicators."""

    transactions: list[InsiderTransaction] = Field(default_factory=list)
    total_buys: int = 0
    total_sells: int = 0
    net_shares: int = 0
    buy_value: float = 0.0
    sell_value: float = 0.0
    net_value: float = 0.0
    c_suite_activity: Optional[str] = None
    cluster_buying: bool = False


class DimensionResult(BaseModel):
    """Result from a single dimension analysis."""

    name: str
    score: float = Field(ge=-1.0, le=1.0)
    weight: float = Field(ge=0.0, le=1.0)
    details: str
    data: dict[str, Any] = Field(default_factory=dict)


class AnalysisRequest(BaseModel):
    """Request model for analysis."""

    ticker: str = Field(..., min_length=1, max_length=10)
    dimensions: list[str] = Field(default_factory=lambda: ["news", "technical", "volume", "options", "insider"])


class BatchAnalysisRequest(BaseModel):
    """Request model for batch analysis."""

    tickers: list[str] = Field(..., min_items=1, max_items=20)
    dimensions: list[str] = Field(default_factory=lambda: ["news", "technical", "volume", "options", "insider"])


class AnalysisResponse(BaseModel):
    """Response model for analysis."""

    ticker: str
    overall_score: float = Field(ge=-1.0, le=1.0)
    recommendation: Recommendation
    trend: Trend
    reasoning: str
    dimensions: dict[str, DimensionResult]
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class BatchAnalysisResponse(BaseModel):
    """Response model for batch analysis."""

    results: list[AnalysisResponse]
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class DimensionInfo(BaseModel):
    """Information about an available dimension."""

    name: str
    description: str
    default_weight: float


class DimensionsListResponse(BaseModel):
    """Response listing available dimensions."""

    dimensions: list[DimensionInfo]


class HistoryEntry(BaseModel):
    """Historical analysis entry."""

    id: int
    ticker: str
    overall_score: float
    recommendation: str
    trend: str
    timestamp: datetime


class HistoryResponse(BaseModel):
    """Response for historical analysis."""

    ticker: str
    entries: list[HistoryEntry]
