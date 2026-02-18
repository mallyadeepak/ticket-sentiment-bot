"""Dimension registry for plugin discovery and management."""
from typing import Type

from app.dimensions.base import BaseDimension


class DimensionRegistry:
    """Registry for managing dimension plugins."""

    _dimensions: dict[str, Type[BaseDimension]] = {}

    @classmethod
    def register(cls, dimension_class: Type[BaseDimension]) -> Type[BaseDimension]:
        """
        Register a dimension class.

        Can be used as a decorator:
            @DimensionRegistry.register
            class MyDimension(BaseDimension):
                ...
        """
        cls._dimensions[dimension_class.name] = dimension_class
        return dimension_class

    @classmethod
    def get(cls, name: str) -> Type[BaseDimension] | None:
        """Get a dimension class by name."""
        return cls._dimensions.get(name)

    @classmethod
    def get_all(cls) -> dict[str, Type[BaseDimension]]:
        """Get all registered dimensions."""
        return cls._dimensions.copy()

    @classmethod
    def get_names(cls) -> list[str]:
        """Get list of all registered dimension names."""
        return list(cls._dimensions.keys())

    @classmethod
    def create_instance(cls, name: str, weight: float | None = None) -> BaseDimension | None:
        """Create an instance of a dimension by name."""
        dimension_class = cls.get(name)
        if dimension_class:
            return dimension_class(weight=weight)
        return None

    @classmethod
    def create_instances(
        cls, names: list[str], weights: dict[str, float] | None = None
    ) -> list[BaseDimension]:
        """Create instances of multiple dimensions."""
        weights = weights or {}
        instances = []
        for name in names:
            instance = cls.create_instance(name, weight=weights.get(name))
            if instance:
                instances.append(instance)
        return instances


def register_all_dimensions():
    """Import all dimension modules to trigger registration."""
    from app.dimensions import news, technical, volume, options, insider  # noqa: F401
