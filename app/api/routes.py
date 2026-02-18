"""API routes for stock sentiment analysis."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import AnalysisHistory
from app.dimensions.registry import DimensionRegistry, register_all_dimensions
from app.models.schemas import (
    AnalysisRequest,
    AnalysisResponse,
    BatchAnalysisRequest,
    BatchAnalysisResponse,
    DimensionInfo,
    DimensionsListResponse,
    HistoryEntry,
    HistoryResponse,
)
from app.services.analyzer import analysis_service

router = APIRouter()


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_ticker(
    request: AnalysisRequest,
    db: Session = Depends(get_db),
):
    """
    Analyze a single stock ticker.

    - **ticker**: Stock symbol (e.g., AAPL, GOOGL, MSFT)
    - **dimensions**: List of dimensions to use (defaults to all available)
    """
    try:
        result = await analysis_service.analyze(
            ticker=request.ticker,
            dimension_names=request.dimensions,
            db=db,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analyze/batch", response_model=BatchAnalysisResponse)
async def analyze_batch(
    request: BatchAnalysisRequest,
    db: Session = Depends(get_db),
):
    """
    Analyze multiple stock tickers.

    - **tickers**: List of stock symbols (max 20)
    - **dimensions**: List of dimensions to use (defaults to all available)
    """
    try:
        results = await analysis_service.analyze_batch(
            tickers=request.tickers,
            dimension_names=request.dimensions,
            db=db,
        )
        return BatchAnalysisResponse(results=results)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/dimensions", response_model=DimensionsListResponse)
async def list_dimensions():
    """List all available analysis dimensions."""
    register_all_dimensions()
    dimensions = DimensionRegistry.get_all()

    dimension_list = []
    for name, dim_class in dimensions.items():
        dimension_list.append(
            DimensionInfo(
                name=dim_class.name,
                description=dim_class.description,
                default_weight=dim_class.default_weight,
            )
        )

    return DimensionsListResponse(dimensions=dimension_list)


@router.get("/history/{ticker}", response_model=HistoryResponse)
async def get_history(
    ticker: str,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """
    Get historical analysis results for a ticker.

    - **ticker**: Stock symbol
    - **limit**: Maximum number of entries to return (default 50)
    """
    ticker = ticker.upper().strip()

    entries = (
        db.query(AnalysisHistory)
        .filter(AnalysisHistory.ticker == ticker)
        .order_by(AnalysisHistory.timestamp.desc())
        .limit(limit)
        .all()
    )

    history_entries = [
        HistoryEntry(
            id=entry.id,
            ticker=entry.ticker,
            overall_score=entry.overall_score,
            recommendation=entry.recommendation,
            trend=entry.trend,
            timestamp=entry.timestamp,
        )
        for entry in entries
    ]

    return HistoryResponse(ticker=ticker, entries=history_entries)


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
