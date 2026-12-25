"""Three tiny invented examples of measurement and feature evidence.

These are standalone tests, not a production metrology API, reimplementation
of cited research, or a reproduction of a private or real measurement study.
"""
from statistics import mean, median
import unittest

GRID = frozenset((x, y) for x in range(3) for y in range(3))


def spatial_evidence(rows):
    """Entire declared 3x3 grid must be present for this fictional assertion."""
    seen = {}
    for location, value in rows:
        if location not in GRID or location in seen or type(value) is not int:
            return "HOLD"
        seen[location] = value
    if seen.keys() != GRID:
        return "HOLD"
    return "SIGNAL" if max(abs(v) for v in seen.values()) > 1 else "NO_SIGNAL"


def huber_location_fixture(values):
    """Huber location for fixed integer examples, delta=1, bounded bisection."""
    lo, hi = float(min(values)), float(max(values))
    for _ in range(50):
        mid = (lo + hi) / 2
        score = sum(max(-1.0, min(1.0, v - mid)) for v in values)
        if score > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def repeat_evidence(rows, expected_ids):
    """Compare the fixture roster before estimating; no imputation."""
    observed = {}
    for key, value in rows:
        if key in observed or type(value) is not int:
            return None
        observed[key] = value
    if len(set(expected_ids)) != len(expected_ids) or observed.keys() != set(expected_ids) or not observed:
        return None
    return huber_location_fixture(tuple(observed.values()))


def row_windows_fixture(values):
    """Exactly four synthetic ordered integer rows, split into two pairs."""
    if len(values) != 4 or any(type(v) is not int for v in values):
        return None
    return (mean(values[:2]), mean(values[2:]))


class PublicMetrologyReferenceExamples(unittest.TestCase):
    # Mean vs local signal; no physical OPC or real sensor geometry.
    def test_global_average_can_hide_local_signal(self):
        observed = [((x, y), 2 if (x, y) == (1, 1) else 0) for x, y in sorted(GRID)]
        self.assertLess(mean(v for _, v in observed), 1)
        self.assertEqual(spatial_evidence(observed), "SIGNAL")

    def test_missing_location_requires_hold(self):
        observed = [(xy, 0) for xy in sorted(GRID - {(1, 1)})]
        self.assertEqual(spatial_evidence(observed), "HOLD")

    def test_roster_replacement_and_duplicates(self):
        clean = [(xy, 0) for xy in sorted(GRID)]
        self.assertEqual(spatial_evidence(clean), "NO_SIGNAL")
        self.assertEqual(spatial_evidence(clean[:-1] + [((3, 0), 0)]), "HOLD")
        self.assertEqual(spatial_evidence(clean[:-1] + [clean[0]]), "HOLD")

    def test_unobserved_physical_change_cannot_be_inferred(self):
        # Both hypothetical truths have identical observed input; withholding
        # is the only result possible from the absent location in this rule.
        clean = [(xy, 0) for xy in sorted(GRID)]
        changed = [(xy, 2 if xy == (1, 1) else 0) for xy in sorted(GRID)]
        self.assertEqual((spatial_evidence(clean), spatial_evidence(changed)),
                         ("NO_SIGNAL", "SIGNAL"))
        clean_seen = [row for row in clean if row[0] != (1, 1)]
        changed_seen = [row for row in changed if row[0] != (1, 1)]
        self.assertEqual(clean_seen, changed_seen)
        self.assertEqual((spatial_evidence(clean_seen), spatial_evidence(changed_seen)),
                         ("HOLD", "HOLD"))

    # Single-vs-majority contamination; hidden clean level stipulated as 0.
    def test_single_outlier(self):
        values = (0, 0, 0, 0, 10)
        self.assertAlmostEqual(huber_location_fixture(values), 0.25)
        self.assertLess(abs(huber_location_fixture(values)), abs(mean(values)))

    def test_majority_contamination_can_revoke_advantage(self):
        values = (0, 0, 10, 10, 10)
        self.assertAlmostEqual(huber_location_fixture(values), 28 / 3)
        self.assertGreater(abs(huber_location_fixture(values)), abs(mean(values)))

    def test_repeat_roster_and_imputation_boundary(self):
        ids = ("a", "b", "c", "d", "e")
        obs = list(zip(ids, (0, 0, 0, 0, 10)))
        self.assertAlmostEqual(repeat_evidence(obs, ids), 0.25)
        self.assertIsNone(repeat_evidence(obs[:-1], ids))
        self.assertIsNone(repeat_evidence(obs[:-1] + [("z", 0)], ids))
        self.assertIsNone(repeat_evidence(obs[:-1] + [obs[0]], ids))
        self.assertIsNone(repeat_evidence(obs, ids + ("a",)))

    # Relative row ordering, not calendar chronology or a learned model.
    def test_equal_global_statistics_different_windows(self):
        block = (0, 0, 2, 2)
        alternating = (0, 2, 0, 2)
        self.assertEqual((mean(block), median(block)), (mean(alternating), median(alternating)))
        self.assertEqual(row_windows_fixture(block), (0, 2))
        self.assertEqual(row_windows_fixture(alternating), (1, 1))

    def test_window_missing_row_and_noninteger_withheld(self):
        for invalid in ((0, 0, 2), (0, 0, None, 2), (0, True, 2, 2)):
            with self.subTest(invalid=invalid):
                self.assertIsNone(row_windows_fixture(invalid))


if __name__ == "__main__":
    unittest.main()
