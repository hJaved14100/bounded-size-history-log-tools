"""Core implementation of :class:`BoundedHistoryLog`.

Design notes
------------
The log is backed by a :class:`collections.deque` with ``maxlen`` set to the
capacity.  ``deque`` already gives us the two properties we care about:

* appending past capacity silently drops the oldest item, and
* iteration walks items in insertion order.

Using ``deque`` instead of a list plus ``pop(0)`` avoids the O(n) shift on
eviction, which matters when the log is used as a rolling buffer on a hot
path.  The trade-off is that random access is O(n) rather than O(1); for a
history log that is rarely indexed by position this is the right call.

Capacity must be a positive integer.  A capacity of zero would make the log
silently discard every append, which is almost never what a caller wants and
is easy to introduce by accident, so it is rejected at construction time.
"""

from __future__ import annotations

from collections import deque
from typing import Deque, Generic, Iterable, Iterator, List, Optional, TypeVar

T = TypeVar("T")


class BoundedHistoryLog(Generic[T]):
    """An append-only log that keeps at most ``capacity`` entries.

    New entries are appended to the end.  When the log is full, appending
evicts the oldest entry so the log never grows past ``capacity``.

    Iteration yields entries from oldest to newest, i.e. in insertion order.

    Parameters
    ----------
    capacity:
        Maximum number of entries to retain.  Must be a positive integer.

    Raises
    ------
    TypeError:
        If ``capacity`` is not an integer.
    ValueError:
        If ``capacity`` is less than 1.
    """

    __slots__ = ("_items", "_capacity")

    def __init__(self, capacity: int) -> None:
        # ``bool`` is a subclass of ``int``; reject it explicitly because
        # ``BoundedHistoryLog(True)`` is almost certainly a bug.
        if isinstance(capacity, bool) or not isinstance(capacity, int):
            raise TypeError("capacity must be an int")
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self._capacity: int = capacity
        self._items: Deque[T] = deque(maxlen=capacity)

    @property
    def capacity(self) -> int:
        """The maximum number of entries this log will retain."""
        return self._capacity

    def append(self, item: T) -> Optional[T]:
        """Append ``item`` to the log.

        Returns the evicted entry if the log was already full, otherwise
        ``None``.  Returning the evicted value lets callers react to drops
        (for example, to count them) without having to inspect the log first.
        """
        evicted: Optional[T] = None
        if len(self._items) == self._capacity:
            evicted = self._items[0]
        self._items.append(item)
        return evicted

    def extend(self, items: Iterable[T]) -> List[T]:
        """Append every item from ``items`` and return the entries evicted.

        The returned list is in eviction order: the first element was evicted
        by the first append, and so on.  If fewer than ``len(items)`` entries
        were evicted (because the log was not yet full) the list is shorter
        than the input.
        """
        evicted: List[T] = []
        for item in items:
            dropped = self.append(item)
            if dropped is not None:
                evicted.append(dropped)
        return evicted

    def clear(self) -> None:
        """Remove all entries, keeping the same capacity."""
        self._items.clear()

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterator[T]:
        # ``iter(deque)`` yields oldest first, which is exactly insertion order.
        return iter(self._items)

    def __reversed__(self) -> Iterator[T]:
        """Iterate from newest to oldest."""
        return reversed(self._items)

    def __getitem__(self, index: int) -> T:
        """Return the entry at ``index`` (0 is the oldest retained entry).

        Negative indices follow normal Python sequence semantics.  Out-of-range
        indices raise :class:`IndexError`, matching ``list``.
        """
        return self._items[index]

    def __contains__(self, item: object) -> bool:
        return item in self._items

    def __repr__(self) -> str:
        return f"BoundedHistoryLog(capacity={self._capacity}, items={list(self._items)!r})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, BoundedHistoryLog):
            return NotImplemented
        return self._capacity == other._capacity and list(self._items) == list(other._items)

    def __hash__(self) -> int:
        # Mutable container: unhashable, like list and deque.
        raise TypeError(f"unhashable type: {type(self).__name__!r}")

    def to_list(self) -> List[T]:
        """Return a snapshot of the current entries as a plain list.

        The list is a copy, so mutating it does not affect the log.
        """
        return list(self._items)
