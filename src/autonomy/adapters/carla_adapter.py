"""Public adapter entry point. Import remains usable without CARLA installed."""
from .m1_adapter import CarlaAdapter

__all__ = ['CarlaAdapter']
