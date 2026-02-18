"""Dimension plugins for stock analysis."""
from app.dimensions.base import BaseDimension
from app.dimensions.registry import DimensionRegistry

__all__ = ["BaseDimension", "DimensionRegistry"]
