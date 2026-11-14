import unittest

from bounded_size_history_log_tools import BoundedHistoryLog


class ConstructionTests(unittest.TestCase):
    def test_capacity_is_stored(self):
        log = BoundedHistoryLog(3)
        self.assertEqual(log.capacity, 3)
        self.assertEqual(len(log), 0)

    def test_capacity_must_be_positive(self):
        with self.assertRaises(ValueError):
            BoundedHistoryLog(0)
        with self.assertRaises(ValueError):
            BoundedHistoryLog(-1)

    def test_capacity_must_be_int(self):
        with self.assertRaises(TypeError):
            BoundedHistoryLog(2.5)
        with self.assertRaises(TypeError):
            BoundedHistoryLog("3")

    def test_bool_capacity_rejected(self):
        with self.assertRaises(TypeError):
            BoundedHistoryLog(True)


class AppendTests(unittest.TestCase):
    def test_append_below_capacity_returns_none(self):
        log = BoundedHistoryLog(3)
        self.assertIsNone(log.append("a"))
        self.assertIsNone(log.append("b"))
        self.assertEqual(len(log), 2)

    def test_append_at_capacity_evicts_oldest(self):
        log = BoundedHistoryLog(3)
        log.append("a")
        log.append("b")
        log.append("c")
        evicted = log.append("d")
        self.assertEqual(evicted, "a")
        self.assertEqual(log.to_list(), ["b", "c", "d"])

    def test_append_evicts_in_order(self):
        log = BoundedHistoryLog(2)
        log.append(1)
        log.append(2)
        self.assertEqual(log.append(3), 1)
        self.assertEqual(log.append(4), 2)
        self.assertEqual(log.to_list(), [3, 4])

    def test_append_none_is_not_confused_with_no_eviction(self):
        # ``None`` is a legitimate value; the return value only signals
        # eviction when the log was full, not when the appended item is None.
        log = BoundedHistoryLog(2)
        self.assertIsNone(log.append(None))
        self.assertIsNone(log.append(None))
        self.assertIsNone(log.append(None))
        self.assertEqual(len(log), 2)

    def test_capacity_one(self):
        log = BoundedHistoryLog(1)
        log.append("a")
        self.assertEqual(log.append("b"), "a")
        self.assertEqual(log.to_list(), ["b"])


class ExtendTests(unittest.TestCase):
    def test_extend_returns_evicted_in_order(self):
        log = BoundedHistoryLog(3)
        evicted = log.extend([1, 2, 3, 4, 5])
        self.assertEqual(evicted, [1, 2])
        self.assertEqual(log.to_list(), [3, 4, 5])

    def test_extend_below_capacity_returns_empty(self):
        log = BoundedHistoryLog(5)
        self.assertEqual(log.extend([1, 2]), [])
        self.assertEqual(log.to_list(), [1, 2])

    def test_extend_accepts_generator(self):
        log = BoundedHistoryLog(2)
        evicted = log.extend(x for x in range(4))
        self.assertEqual(evicted, [0, 1])
        self.assertEqual(log.to_list(), [2, 3])


class IterationTests(unittest.TestCase):
    def test_iteration_is_insertion_order(self):
        log = BoundedHistoryLog(4)
        log.extend(["a", "b", "c"])
        self.assertEqual(list(log), ["a", "b", "c"])

    def test_iteration_after_eviction(self):
        log = BoundedHistoryLog(2)
        log.extend([1, 2, 3, 4])
        self.assertEqual(list(log), [3, 4])

    def test_reversed_is_newest_first(self):
        log = BoundedHistoryLog(3)
        log.extend([1, 2, 3])
        self.assertEqual(list(reversed(log)), [3, 2, 1])

    def test_indexing(self):
        log = BoundedHistoryLog(3)
        log.extend(["a", "b", "c"])
        self.assertEqual(log[0], "a")
        self.assertEqual(log[-1], "c")
        with self.assertRaises(IndexError):
            _ = log[3]

    def test_contains(self):
        log = BoundedHistoryLog(3)
        log.extend(["a", "b"])
        self.assertIn("a", log)
        self.assertNotIn("z", log)


class ClearAndSnapshotTests(unittest.TestCase):
    def test_clear_keeps_capacity(self):
        log = BoundedHistoryLog(3)
        log.extend([1, 2, 3])
        log.clear()
        self.assertEqual(len(log), 0)
        self.assertEqual(log.capacity, 3)
        log.append(9)
        self.assertEqual(log.to_list(), [9])

    def test_to_list_returns_a_copy(self):
        log = BoundedHistoryLog(3)
        log.extend([1, 2])
        snapshot = log.to_list()
        snapshot.append(99)
        self.assertEqual(log.to_list(), [1, 2])


class EqualityTests(unittest.TestCase):
    def test_equal_logs(self):
        a = BoundedHistoryLog(3)
        b = BoundedHistoryLog(3)
        a.extend([1, 2])
        b.extend([1, 2])
        self.assertEqual(a, b)

    def test_different_capacity_not_equal(self):
        a = BoundedHistoryLog(3)
        b = BoundedHistoryLog(4)
        a.append(1)
        b.append(1)
        self.assertNotEqual(a, b)

    def test_unhashable(self):
        log = BoundedHistoryLog(2)
        with self.assertRaises(TypeError):
            hash(log)

    def test_repr(self):
        log = BoundedHistoryLog(2)
        log.append("x")
        self.assertEqual(repr(log), "BoundedHistoryLog(capacity=2, items=['x'])")


if __name__ == "__main__":
    unittest.main()
