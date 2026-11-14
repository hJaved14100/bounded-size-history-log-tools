"""Bounded size history log tools.

A fixed-capacity append-only collection that evicts the oldest entry once
capacity is reached, and iterates in insertion order.
"""

from .core import BoundedHistoryLog

__all__ = ["BoundedHistoryLog"]
