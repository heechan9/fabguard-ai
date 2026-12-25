"""Public toy counterexamples, not a production genealogy implementation."""
import unittest
from collections import Counter

# Entirely fictional 4-to-8-to-4 lot graph; stage and quantity are known
# by the separately declared reference. No file or network access.
ROOTS = tuple(f"r{i}" for i in range(4))
MIDS = tuple(f"m{i}{j}" for i in range(4) for j in range(2))
FINALS = tuple(f"f{i}" for i in range(4))
NODES = tuple((x, 0, 2) for x in ROOTS) + tuple((x, 1, 1) for x in MIDS) + tuple((x, 2, 2) for x in FINALS)
EDGES = tuple((f"r{i}", f"m{i}{j}", 1) for i in range(4) for j in range(2)) + tuple(
    (f"m{i // 2 * 2 + k}{i % 2}", f"f{i}", 1)
    for i in range(4) for k in range(2)
)


def toy_balance(nodes, edges):
    """Only the narrow conservation/stage assertion for these fixed tuples."""
    if any(type(row) is not tuple or len(row) != 3 for row in (*nodes, *edges)):
        return False
    if any(type(key) is not str or not key or type(stage) is not int
           or stage not in (0, 1, 2) or type(qty) is not int or qty <= 0
           for key, stage, qty in nodes):
        return False
    if any(type(p) is not str or type(c) is not str or type(q) is not int
           or q <= 0 for p, c, q in edges):
        return False
    by_id = {key: (stage, qty) for key, stage, qty in nodes}
    if len(by_id) != len(nodes) or len({(p,c) for p,c,_ in edges}) != len(edges):
        return False
    inbound, outbound = Counter(), Counter()
    for parent, child, amount in edges:
        if parent not in by_id or child not in by_id:
            return False
        if by_id[child][0] != by_id[parent][0] + 1 or type(amount) is not int or amount <= 0:
            return False
        inbound[child] += amount
        outbound[parent] += amount
    return bool(nodes) and all(
        inbound[key] == (qty if stage > 0 else 0)
        and outbound[key] == (qty if stage < 2 else 0)
        for key, (stage, qty) in by_id.items()
    )


def declared_snapshot_matches(nodes, edges, alarm_roots, reference):
    """Compare these toy records exactly, before any ranking.

    Reference identity and truth are stipulated, not authenticated. A fabricated
    reference could agree with an incomplete observation, so this is not an
    ingestion API or physical completeness/authentication guarantee.
    """
    expected_nodes, expected_edges, expected_alarms = reference
    return (
        toy_balance(nodes, edges) and toy_balance(expected_nodes, expected_edges)
        and Counter(nodes) == Counter(expected_nodes)
        and Counter(edges) == Counter(expected_edges)
        and Counter(alarm_roots) == Counter(expected_alarms)
        and bool(alarm_roots)
        and len(set(alarm_roots)) == len(alarm_roots)
        and set(alarm_roots) <= {key for key, stage, _ in nodes if stage == 0}
    )


def toy_selection(nodes, edges, alerts, reference, budget=2):
    """No output of selected IDs if the declared snapshot does not match."""
    if type(budget) is not int or not 0 <= budget <= 4:
        raise ValueError("invalid toy budget")
    if not declared_snapshot_matches(nodes, edges, alerts, reference):
        return None
    # Iterative reachability rather than a classifier. A fixed score order
    # breaks ties; exposure in the exercise is defined separately below.
    reachable = set(alerts)
    for _ in range(2):
        reachable |= {child for parent, child, _ in edges if parent in reachable}
    order = ("f2", "f0", "f3", "f1")
    pool = {key for key, stage, _ in nodes if stage == 2}
    if pool != set(order):
        return None
    return tuple(sorted(order, key=lambda key: key not in reachable)[:budget])


class PublicLotGenealogyExample(unittest.TestCase):
    def setUp(self):
        self.reference = (NODES, EDGES, ("r0",))

    def test_balanced_complete_graph(self):
        self.assertTrue(toy_balance(NODES, EDGES))
        self.assertEqual(toy_selection(NODES, EDGES, ("r0",), self.reference), ("f0", "f1"))

    def test_reordering_is_not_changed_identity(self):
        self.assertEqual(toy_selection(NODES[::-1], EDGES[::-1], ("r0",), self.reference), ("f0", "f1"))

    def test_whole_balanced_component_omission(self):
        removed = {"r2", "r3", "m20", "m21", "m30", "m31", "f2", "f3"}
        nodes = tuple(row for row in NODES if row[0] not in removed)
        edges = tuple(row for row in EDGES if row[0] not in removed and row[1] not in removed)
        self.assertTrue(toy_balance(nodes, edges))
        self.assertIsNone(toy_selection(nodes, edges, ("r0",), self.reference))

    def test_same_count_balanced_rewire(self):
        rewired = tuple(
            (p, "f2" if p == "m00" else "f0" if p == "m20" else c, q)
            for p, c, q in EDGES
        )
        self.assertEqual(len(rewired), len(EDGES))
        self.assertTrue(toy_balance(NODES, rewired))
        self.assertIsNone(toy_selection(NODES, rewired, ("r0",), self.reference))

    def test_alarm_roster_and_duplicate(self):
        for wrong in ((), ("r2",), ("r0", "r0")):
            with self.subTest(wrong=wrong):
                self.assertIsNone(toy_selection(NODES, EDGES, wrong, self.reference))
        self.assertIsNone(toy_selection(NODES + (NODES[0],), EDGES, ("r0",), self.reference))

    def test_exact_equal_budget_and_wrong_alert_effect(self):
        # Ground truth is a hand-declared toy set, not inferred defects.
        truth = {"f0", "f1"}
        flat = ("f2", "f0")
        correct = toy_selection(NODES, EDGES, ("r0",), self.reference)
        wrong = toy_selection(NODES, EDGES, ("r2",), (NODES, EDGES, ("r2",)))
        self.assertEqual((len(flat), len(correct), len(wrong)), (2, 2, 2))
        self.assertEqual((len(set(flat) & truth), len(set(correct) & truth),
                          len(set(wrong) & truth)), (1, 2, 0))

    def test_reference_is_not_authentication(self):
        # An independently wrong declaration can be internally self-consistent.
        self.assertTrue(declared_snapshot_matches(NODES, EDGES, ("r2",), (NODES, EDGES, ("r2",))))
        self.assertEqual(toy_selection(NODES, EDGES, ("r2",), (NODES, EDGES, ("r2",))), ("f2", "f3"))

    def test_numeric_type_not_coerced(self):
        for value in (2.0, True, "2"):
            with self.subTest(value=value):
                nodes = ((ROOTS[0], 0, value),) + NODES[1:]
                self.assertFalse(toy_balance(nodes, EDGES))
                self.assertIsNone(toy_selection(nodes, EDGES, ("r0",), self.reference))

    def test_quantity_damage(self):
        edges = EDGES[:-1] + ((EDGES[-1][0], EDGES[-1][1], 2),)
        self.assertFalse(toy_balance(NODES, edges))
        self.assertIsNone(toy_selection(NODES, edges, ("r0",), self.reference))


if __name__ == "__main__":
    unittest.main()
