"""Artificial identities and outcomes only."""

from dataclasses import replace
from itertools import combinations, product
import unittest

from research.synthetic_holdout import Counts, Example, check_partitions, compare_picks


def example(name, group):
    return Example(case=name, group=group, fingerprint="input-" + name)


class TestSyntheticHoldout(unittest.TestCase):
    def setUp(self):
        self.train = [example("t", "past")]
        self.test = [example("a", "next"), example("b", "next"), example("c", "other")]
        self.args = dict(
            training=self.train,
            evaluation=self.test,
            answers=[("b", 0), ("a", 1), ("c", 1)],
            baseline=["a", "b"],
            candidate=["a", "c"],
            budget=2,
        )

    def reject(self, **changes):
        with self.assertRaises(ValueError):
            compare_picks(**{**self.args, **changes})

    def test_shared_group_within_evaluation(self):
        cases = check_partitions(training=iter(self.train), evaluation=iter(self.test))
        self.assertEqual(cases, frozenset("abc"))

    def test_order_independent_answers(self):
        got = compare_picks(**self.args)
        self.assertEqual(got, Counts(budget=2, positives=2, baseline_hits=1, candidate_hits=2,
                                     shared_selections=1, gained=1, lost=0))

    def test_partition_overlap(self):
        for field in ("case", "group", "fingerprint"):
            with self.subTest(field=field):
                self.reject(training=[replace(self.train[0], **{field: getattr(self.test[0], field)})])

    def test_empty_or_repeated(self):
        self.reject(training=[])
        self.reject(evaluation=[])
        self.reject(training=self.train * 2)
        self.reject(evaluation=self.test + [replace(self.test[0], case="z")])
        self.reject(evaluation=self.test + [replace(self.test[0], fingerprint="fresh")])

    def test_tokens(self):
        self.reject(training=[replace(self.train[0], group=" ")])
        self.reject(training=[replace(self.train[0], case="t\n")])
        self.reject(training=[replace(self.train[0], fingerprint=None)])
        self.reject(training=["t"])

    def test_budget(self):
        for value in (True, 0, -1, 4, 2.0, "2"):
            self.reject(budget=value)
        self.reject(baseline=["a"], candidate=["b"])

    def test_picks(self):
        for key in ("baseline", "candidate"):
            for items in (["a", "a"], ["a", "t"], ["a"], ["a", "b", "c"], "ab"):
                self.reject(**{key: items})

    def test_exact_answers(self):
        a = self.args["answers"]
        self.reject(answers=a[:-1])
        self.reject(answers=a + [a[0]])
        self.reject(answers=a + [("t", 0)])
        for value in (True, 1.0, "1", -1, 2, None):
            self.reject(answers=[("b", value), *a[1:]])

    def test_all_small_binary_panels(self):
        keys = tuple("abc")
        for labels in product((0, 1), repeat=len(keys)):
            for budget in range(1, len(keys) + 1):
                for left, right in product(combinations(keys, budget), repeat=2):
                    got = compare_picks(
                        training=self.train, evaluation=self.test, answers=zip(keys, labels),
                        baseline=iter(left), candidate=iter(right), budget=budget,
                    )
                    changes = [v * (int(k in right) - int(k in left)) for k, v in zip(keys, labels)]
                    expected = dict(zip(keys, labels))
                    self.assertEqual(got.baseline_hits, sum(expected[k] for k in left))
                    self.assertEqual(got.candidate_hits, sum(expected[k] for k in right))
                    self.assertEqual(got.budget, budget)
                    self.assertEqual(got.shared_selections, sum(k in right for k in left))
                    self.assertEqual(got.gained, changes.count(1))
                    self.assertEqual(got.lost, changes.count(-1))
                    self.assertEqual(got.candidate_hits - got.baseline_hits, sum(changes))
                    self.assertEqual(got.positives, sum(labels))


if __name__ == "__main__":
    unittest.main()
