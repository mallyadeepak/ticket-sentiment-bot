"""Abstract base class for dimension plugins."""
from abc import ABC, abstractmethod

from app.models.schemas import DimensionResult


class BaseDimension(ABC):
    """Abstract base class that all dimensions must inherit from."""

    name: str
    description: str
    default_weight: float

    def __init__(self, weight: float | None = None):
        """Initialize the dimension with optional custom weight."""
        self.weight = weight if weight is not None else self.default_weight

    @abstractmethod
    async def analyze(self, ticker: str) -> DimensionResult:
        """
        Analyze a ticker and return dimension-specific results.

        Args:
            ticker: Stock ticker symbol (e.g., "AAPL")

        Returns:
            DimensionResult containing score, details, and dimension-specific data
        """
        pass

    def get_info(self) -> dict:
        """Get dimension metadata."""
        return {
            "name": self.name,
            "description": self.description,
            "default_weight": self.default_weight,
        }
