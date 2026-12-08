# bounded-size-history-log-tools

A fixed-capacity append-only log that drops the oldest entry once it is full,
and iterates in insertion order.

```python
from bounded_size_history_log_tools import BoundedHistoryLog

log = BoundedHistoryLog(3)
log.append("start")
log.append("ready")
log.append("serving")

# The fourth append evicts "start" and returns it.
evicted = log.append("stopping")
assert evicted == "start"

assert list(log) == ["ready", "serving", "stopping"]
assert log.to_list() == ["ready", "serving", "stopping"]
```

## Why this exists

A rolling buffer of the last N events is a recurring need: recent log lines,
the last few state transitions, a small ring of samples for a status page. The
usual answer is a `list` plus `pop(0)`, which is O(n) per eviction, or a bespoke
index bookkeeping dance that is easy to get wrong at the wrap point.

This library wraps `collections.deque` with `maxlen` set, which gives O(1)
eviction and insertion-order iteration for free, and exposes just enough of the
sequence interface to be usable without re-implementing `deque`. The trade-off
is deliberate: random access is O(n) because the backing store is a deque, not
a list. If you need frequent indexing by position, this is the wrong container.

## The edge case you will hit

`append` returns the evicted entry, or `None` if nothing was evicted. That
means a log whose entries can themselves be `None` cannot be distinguished by
return value alone. In that case check `len(log) == log.capacity` before
appending, or use `extend`, which returns a list of evicted values and is
unambiguous.

Capacity must be a positive `int`; `BoundedHistoryLog(0)` raises `ValueError`
and `BoundedHistoryLog(True)` raises `TypeError` (`bool` is rejected even
though it is an `int` subclass).

## API

- `BoundedHistoryLog(capacity)` — construct with a positive integer capacity.
- `log.append(item)` — append; returns the evicted item or `None`.
- `log.extend(iterable)` — append many; returns a list of evicted items in
  eviction order.
- `log.clear()` — drop all entries, keep capacity.
- `log.to_list()` — return a copy of the current entries, oldest first.
- `len(log)`, `iter(log)`, `reversed(log)`, `log[i]`, `item in log`,
  `log == other`, `repr(log)`.

`BoundedHistoryLog` is unhashable, like `list` and `deque`.

## Design notes

The window stores values eagerly rather than keeping running aggregates. Running
sums drift with floating point over long streams, and recomputing from a small
buffer is cheap enough that the drift is not worth the speed.

