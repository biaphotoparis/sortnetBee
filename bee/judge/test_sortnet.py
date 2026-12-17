"""Tests of sortnet.py (the verifier): python3 -I -B bee/judge/test_sortnet.py  (in the sandbox, no network)."""
import itertools
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import sortnet  # noqa: E402
from batcher import batcher  # noqa: E402


def text(comps):
    return "".join(f"{i} {j}\n" for i, j in comps).encode()


def brute_sorts(comps, n):
    """The plain check, one 0-1 input at a time (small n only)."""
    for bits in itertools.product((0, 1), repeat=n):
        v = list(bits)
        for i, j in comps:
            if v[i] > v[j]:
                v[i], v[j] = v[j], v[i]
        if any(v[t] > v[t + 1] for t in range(n - 1)):
            return False
    return True


class TestCheck(unittest.TestCase):
    def test_agrees_with_the_plain_check_on_small_networks(self):
        sortnet.INNER_BITS = 4   # small blocks: the outer loops and the decoding of an input get exercised
        rng = random.Random(7)
        try:
            for n in range(2, 11):
                good = batcher(n)
                self.assertTrue(brute_sorts(good, n))
                self.assertIsNone(sortnet.check_sorts(good, n), n)
                for _ in range(40):
                    comps = list(good)
                    del comps[rng.randrange(len(comps))]                    # one comparator less
                    if rng.random() < 0.5 and comps:                        # sometimes a swapped pair of comparators
                        a, b = rng.randrange(len(comps)), rng.randrange(len(comps))
                        comps[a], comps[b] = comps[b], comps[a]
                    if not comps:
                        continue
                    expected = brute_sorts(comps, n)
                    found = sortnet.check_sorts(comps, n)
                    self.assertEqual(expected, found is None, (n, comps))
                    if found is not None:                                   # the input it names is really unsorted
                        out = sortnet._apply(comps, found)
                        self.assertNotEqual(out, "".join(sorted(found)), (n, comps, found))
        finally:
            sortnet.INNER_BITS = 22

    def test_batcher_sorts_every_case(self):
        for n in range(sortnet.MIN_N, sortnet.MAX_N + 1):
            self.assertIsNone(sortnet.check_sorts(batcher(n), n), n)

    def test_one_comparator_less_is_refused_for_n17_and_n32(self):
        for n in (17, 32):
            comps = batcher(n)
            for cut in (0, len(comps) // 2, len(comps) - 1):
                wrong = comps[:cut] + comps[cut + 1:]
                if sortnet.check_sorts(wrong, n) is None:
                    self.fail(f"n={n}: removing comparator {cut} still sorts, or the check is wrong")


class TestFormat(unittest.TestCase):
    def bad(self, data, n=17):
        with self.assertRaises(sortnet.Bad):
            sortnet.parse(data, n)

    def test_the_format(self):
        self.assertEqual(sortnet.parse(b"0 1\n3 16\n", 17), [(0, 1), (3, 16)])
        for data in (b"", b"0 1", b"0  1\n", b"1 0\n", b"2 2\n", b"0 17\n", b"00 1\n", b"-1 3\n", b"0 1\n\n",
                     b"0 1\r\n", b" 0 1\n", b"0 1 \n", b"a b\n", "0 ١\n".encode()):
            self.bad(data)
        self.bad(b"0 1\n" * (sortnet.MAX_COMPARATORS + 1))

    def test_the_cases(self):
        self.assertEqual(sortnet.network_path("n17"), (17, "networks/n17.txt"))
        for name in ("n16", "n33", "17", "n017", "n17.txt", "../n17", None, ""):
            with self.assertRaises(sortnet.Bad):
                sortnet.network_path(name)


class TestFigure(unittest.TestCase):
    def test_size_depth_and_excess(self):
        data = text(batcher(17))
        size, depth = sortnet.figure(data, 17)
        self.assertEqual((size, depth), (len(batcher(17)), sortnet.depth_of(batcher(17), 17)))
        # beating a record: fewer comparators, or as many and fewer layers; not the same, not more
        self.assertLessEqual(sortnet.excess((70, 20), (71, 12)), 0)
        self.assertLessEqual(sortnet.excess((71, 11), (71, 12)), 0)
        self.assertEqual(sortnet.excess((71, 12), (71, 12)), 1)
        self.assertGreater(sortnet.excess((72, 5), (71, 12)), 0)
        self.assertGreater(sortnet.excess((71, 13), (71, 12)), 0)

    def test_depth_is_the_schedule_as_soon_as_possible(self):
        self.assertEqual(sortnet.depth_of([(0, 1), (2, 3), (0, 2), (1, 3), (1, 2)], 4), 3)
        self.assertEqual(sortnet.depth_of([(0, 1), (1, 2)], 3), 2)

    def test_not_a_sorting_network_says_why(self):
        with self.assertRaises(sortnet.Bad) as cm:
            sortnet.figure(text(batcher(17)[:-1]), 17)
        self.assertIn("does not sort", str(cm.exception))

    def test_too_heavy_is_refused_in_words(self):
        # a sorting network with a one-comparator first layer on 32 wires: insertion-like, over the bound
        comps = [(0, 1)] + [(i, i + 1) for i in range(1, 31)] * 1
        with self.assertRaises(sortnet.Bad):
            sortnet.figure(text(comps), 32)

    def test_records_table(self):
        table = sortnet.records(os.path.join(HERE, "records.tsv"))
        self.assertEqual(sorted(table), list(range(17, 33)))
        self.assertEqual(table[17], (71, 12))
        self.assertEqual(table[29], (164, 15))
        self.assertEqual(table[32], (185, 14))


if __name__ == "__main__":
    unittest.main()
