"""Use checks.py synthetic, or checks.py replay SECOM_ZIP OUTPUT_ROOT."""

import argparse
import errno
import io
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import study as s

# isort: split
import followup as f
import numpy as np
import pandas as pd
import summary


def publication_limit(folder):
    """Probe a new target on this filesystem before testing a contested one."""
    parent = Path(folder)
    with tempfile.TemporaryDirectory(dir=parent) as td:
        stage = Path(td) / "source"
        target = Path(td) / "target"
        stage.mkdir()
        try:
            s.publish_new(stage, target)
        except NotImplementedError as exc:
            if str(exc) != "Atomic exclusive directory rename unavailable":
                raise
            problem = exc
        except OSError as exc:
            if exc.errno not in {errno.ENOSYS, errno.EOPNOTSUPP, errno.EINVAL}:
                raise
            problem = exc
        else:
            if not target.is_dir() or stage.exists():
                raise AssertionError("invalid probe rename")
            return None
        if not stage.is_dir() or target.exists():
            raise AssertionError("unsupported rename changed state")
        return problem


class Synthetic(unittest.TestCase):
    def publication_error(self, limitation):
        if limitation is None:
            return self.assertRaisesRegex(ValueError, "^use new folder$")
        return self.assertRaises(type(limitation))

    def check_limitation(self, expected, actual):
        if isinstance(expected, OSError):
            self.assertEqual(actual.errno, expected.errno)
        elif expected is not None:
            self.assertEqual(str(expected), str(actual))

    def test_unsupported_publication(self):
        for failure in (
            NotImplementedError("Atomic exclusive directory rename unavailable"),
            OSError(errno.EOPNOTSUPP, "no exclusive rename"),
        ):
            with (
                self.subTest(failure=failure),
                patch.object(s, "publish_new", side_effect=failure),
            ):
                self.check_preserve_concurrent_report()
                self.check_protect_empty_destination_at_publication()
                self.check_staged_reports_and_retry()
        with (
            tempfile.TemporaryDirectory() as td,
            patch.object(s, "publish_new", side_effect=OSError(errno.EIO, "io error")),
            self.assertRaisesRegex(OSError, "io error"),
        ):
            publication_limit(td)

    def test_boundary(self):
        t = pd.Series(
            pd.to_datetime(["2026-01-01", "2026-01-10", "2026-01-17", "2026-01-17"])
        )
        self.assertEqual(s.history(t, 2, 7).tolist(), [True, False, False, False])
        self.assertEqual(s.history(t, 3, 0).tolist(), [True, True, False, False])

    def test_ks_equality(self):
        a = np.r_[np.zeros(90), np.ones(10)]
        b = np.r_[np.zeros(70), np.ones(30)]
        self.assertEqual(s.ks(a, b), 0.2)
        self.assertFalse(s.flags(np.array([s.ks(a, b)]))[1])
        self.assertTrue(s.flags(np.array([0.21, 0.2, 0.2, 0.1, 0.1, np.nan]))[1])
        self.assertFalse(s.flags(np.array([np.nan]))[1])

    def test_overlap_and_repeats(self):
        self.assertEqual(s.ks(np.arange(100), np.arange(100)[::-1]), 0)
        self.assertEqual(s.ks(np.zeros(50), np.ones(51)), 1)

    def test_nan_and_half_shift(self):
        a = np.zeros((100, 3))
        b = np.ones((100, 3))
        b[:, 0] = 0
        b[:71, 2] = np.nan
        b[-1, 1] = np.nan
        d, gap, flag, alarm = s.drift(a, b)
        self.assertTrue(np.isnan(d[2]) and alarm)
        self.assertEqual(flag.tolist(), [False, True, False])
        z = s.correct(b, gap, flag)
        self.assertTrue(np.array_equal(z[:, [0, 2]], b[:, [0, 2]], equal_nan=True))
        self.assertTrue(np.isnan(z[-1, 1]) and np.all(z[:-1, 1] == 0.5))

    def test_identity(self):
        a = np.random.default_rng(1).normal(size=(100, 8))
        a[0, 0] = np.nan
        shift = s.drift(a, a)
        self.assertFalse(shift[-1])
        ids = np.arange(100)
        scores, r = s.rf_scores(a, a, ids % 4 == 0, ids, 10, shift, 1)
        self.assertGreater(np.ptp(scores), 0)
        self.assertEqual(
            set(r),
            {
                "rf",
                "drift",
                "ungated_shift",
                *(f"shuffle_sensor_{i:02}" for i in range(20)),
            },
        )
        expected = s.rank(scores, ids)
        independently_sorted = sorted(range(100), key=lambda j: (-scores[j], j))
        np.testing.assert_array_equal(np.argsort(expected), independently_sorted)
        for v in r.values():
            np.testing.assert_array_equal(v, expected)

    def test_conditional_cluster_stability(self):
        # The gate resamples failure rows in one fixed historical coordinate system.
        gen = np.random.default_rng(947)
        x = pd.DataFrame(gen.normal(size=(200, 8)))
        x.iloc[::7, 2] = np.nan
        y = np.arange(200) % 4 == 0
        test = pd.DataFrame(gen.normal(size=(100, 8)))
        seed = 925
        z, truth, _ = s.expert_inputs(x, y, test)
        historical = z[truth]
        self.assertEqual(len(historical), 50)
        real_fit = s.KMeans.fit
        inputs = []

        def capture(estimator, data, *args, **kwargs):
            inputs.append(data.copy())
            return real_fit(estimator, data, *args, **kwargs)

        with patch.object(s.KMeans, "fit", capture):
            _, details = s.experts(x, y, test, np.arange(100), seed)
        self.assertEqual(len(inputs), 11)
        np.testing.assert_array_equal(inputs[0], historical)
        baseline = s.KMeans(n_clusters=2, n_init=10, random_state=seed).fit_predict(
            historical
        )
        draws = np.random.default_rng(seed + 1)
        agreement = []
        for i, observed in enumerate(inputs[1:]):
            idx = np.sort(draws.choice(50, 40, replace=False))
            np.testing.assert_array_equal(observed, historical[idx])
            labels = s.KMeans(
                n_clusters=2, n_init=10, random_state=seed + i + 2
            ).fit_predict(historical[idx])
            agreement.append(s.adjusted_rand_score(baseline[idx], labels))
        self.assertAlmostEqual(details["ari"], float(np.median(agreement)))

    def test_no_alarm_placebos_match_applied_count(self):
        a = np.random.default_rng(432).normal(size=(100, 10))
        b = a.copy()
        b[:, 0] += 8
        shift = s.drift(a, b)
        self.assertEqual(shift[2].sum(), 1)
        self.assertFalse(shift[3])
        with patch.object(s, "correct", wraps=s.correct) as correction:
            _, ranks = s.rf_scores(
                a, b, np.arange(100) % 4 == 0, np.arange(100), 7, shift, 12
            )
        self.assertEqual(correction.call_count, 2 + s.REPS)
        for i, call in enumerate(correction.call_args_list[2:]):
            self.assertEqual(call.args[2].size, 0)
            np.testing.assert_array_equal(ranks[f"shuffle_sensor_{i:02}"], ranks["rf"])

    def test_reference_metadata(self):
        base = pd.read_csv(s.HERE / "rf_saved.csv")
        s.validate_reference(base)
        for col, val in [
            ("phase", "wrong"),
            ("model", "RF12"),
            ("seed", -1),
            ("loss", 1),
        ]:
            changed = base.copy()
            changed.loc[0, col] = val
            with self.subTest(col=col), self.assertRaisesRegex(ValueError, "RF"):
                s.validate_reference(changed)

    def test_ties_budget(self):
        ids = np.arange(99, -1, -1)
        self.assertTrue(np.array_equal(s.rank(np.ones(100), ids), ids + 1))
        for a, b in [
            (np.ones(100), np.zeros(100)),
            (np.zeros(99), np.arange(99)),
            (np.full(100, np.nan), ids),
        ]:
            with self.assertRaises(ValueError):
                s.rank(a, b)
        with self.assertRaisesRegex(ValueError, "^rank permutation$"):
            s.compare(ids < 10, ids, ids + 1)

    def test_budget_boundaries(self):
        ids = np.arange(100)
        ten = ids < 10
        s.require_budget(ten, ten)
        for n in (9, 11):
            wrong = ids < n
            for before, after in ((ten, wrong), (wrong, ten), (wrong, wrong)):
                with self.assertRaisesRegex(ValueError, "^budget$"):
                    s.require_budget(before, after)
        with patch.object(s, "require_budget", wraps=s.require_budget) as check:
            pair = s.compare(ten, ids + 1, 100 - ids)
        check.assert_called_once()
        np.testing.assert_array_equal(check.call_args.args[0], ids >= 90)
        np.testing.assert_array_equal(check.call_args.args[1], ten)
        self.assertEqual(pair, {"hits": 10, "gained": 10, "lost": 0, "swapped": 10})

    def test_missing_parent_before_compute(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for parent in (root / "missing", root / "file"):
                if parent.name == "file":
                    parent.write_bytes(b"unchanged")
                dest = parent / "out"
                with self.assertRaisesRegex(ValueError, "^missing output parent$"):
                    s.main("unused", dest)
                with self.assertRaisesRegex(ValueError, "^missing output parent$"):
                    f.main("unused", "unused", dest)
                with self.assertRaisesRegex(ValueError, "^missing output parent$"):
                    summary.export({}, dest)
                self.assertFalse(dest.exists())
            self.assertEqual((root / "file").read_bytes(), b"unchanged")
            self.assertFalse((root / "missing").exists())

    def test_miss_buckets(self):
        for n, name in [
            (10, "partial"),
            (11, "near"),
            (20, "near"),
            (21, "middle"),
            (50, "middle"),
            (51, "deep"),
        ]:
            self.assertEqual(s.category(np.array([n, 70, 75])), name)
        self.assertEqual(s.category(np.array([1, 4, 10])), "all_hit")

    def test_gate(self):
        self.assertTrue(s.stable(10, 0.6))
        self.assertFalse(s.stable(9, 1))
        self.assertFalse(s.stable(100, 0.5999))

    def test_current_future_and_unconfirmed_labels(self):
        rng = np.random.default_rng(170)
        x = pd.DataFrame(rng.normal(size=(450, 10)))
        x.iloc[::5, 2] = np.nan
        t = pd.Series(pd.date_range("2026-01-01", periods=450, freq="h"))
        y = np.arange(450) % 5 == 0
        ids = np.arange(450)
        h = s.history(t, 275, 7)
        x2 = x.copy()
        x2.iloc[375:] = 1e6
        x2.iloc[h.sum() : 275] = -1e6
        y2 = y.copy()
        y2[~h] = ~y2[~h]
        m1, a = s.fit((x, t, y, ids), 275, 7)
        m2, b = s.fit((x2, t, y2, ids), 275, 7)
        self.assertEqual(m1, m2)
        # A positive control changes *only* the labels of eligible past rows.
        # A constant predictor can satisfy invariance but cannot pass this check.
        self.assertEqual(m1["train"], 107)
        self.assertEqual(m1["train_fail"], 22)
        history_labels = y.copy()
        history_labels[:107] = x.iloc[:107, 0].to_numpy() > 0
        m3, shifted = s.fit((x, t, history_labels, ids), 275, 7)
        self.assertEqual(m3["train_fail"], int(history_labels[:107].sum()))
        self.assertNotEqual(m3["train_fail"], m1["train_fail"])
        for outputs in (a, b, shifted):
            self.assertEqual(
                tuple(item[0] for item in outputs), (20260822, 20260823, 20260824)
            )
            for _, scores, ranks in outputs:
                self.assertEqual(scores.shape, (100,))
                self.assertTrue(np.isfinite(scores).all())
                self.assertTrue(((scores >= 0) & (scores <= 1)).all())
                self.assertGreater(np.ptp(scores), 0)
                np.testing.assert_array_equal(ranks["rf"], s.rank(scores, ids[275:375]))
                self.assertEqual(set(ranks), s.METHODS)
                self.assertEqual(len(ranks), 46)
                for vector in ranks.values():
                    np.testing.assert_array_equal(np.sort(vector), np.arange(1, 101))
        for (_, raw, ranks), (_, changed, other) in zip(a, shifted, strict=True):
            self.assertFalse(np.allclose(raw, changed))
            self.assertFalse(np.array_equal(ranks["rf"] <= 10, other["rf"] <= 10))
            self.assertFalse(
                np.array_equal(ranks["pooled"] <= 10, other["pooled"] <= 10)
            )
        for (seed, p, ra), (seed2, q, rb) in zip(a, b, strict=True):
            self.assertTrue(
                seed == seed2 and np.array_equal(p, q) and ra.keys() == rb.keys()
            )
            for key in ra:
                self.assertTrue(np.array_equal(ra[key], rb[key]))

    def test_unseen_future_features_do_not_fit(self):
        a = pd.DataFrame(
            {
                "a": [1, 1, 1, 1],
                "b": [2, 3, 4, 5],
                "c": [2, 3, 4, 5],
                "d": [3, np.nan, np.nan, np.nan],
            }
        )
        b = a * 3
        b["a"] = [2, 3, 4, 5]
        fit, test = s.select_inputs(a, b)
        self.assertEqual(fit.shape, (4, 1))
        self.assertEqual(test.ravel().tolist(), [6, 9, 12, 15])

    def test_integrity_and_output(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad"
            p.write_bytes(b"invalid")
            with self.assertRaises(ValueError):
                s.load(p)
            with self.assertRaises(ValueError):
                s.checked(p, s.REF, 1024)
            with self.assertRaisesRegex(ValueError, "^use new folder$"):
                s.main("unused", td)
            with self.assertRaisesRegex(ValueError, "^use new folder$"):
                f.main("unused", "unused", td)
            with self.assertRaises(ValueError):
                summary.summarize(td)

    def test_secondary_mask_training(self):
        # The 180 fit rows split evenly between zero and 80% missing.
        # Leaking the 20 reserved normals moves the median to 0 or 0.8.
        y = np.arange(200) % 2 == 0
        cal = np.flatnonzero(~y)[4::5]
        keep = np.ones(len(y), bool)
        keep[cal] = False
        x = pd.DataFrame(np.ones((200, 10)))
        x.iloc[np.flatnonzero(keep)[:90], :8] = np.nan
        expected = x.iloc[keep].isna().mean(axis=1).median()
        self.assertAlmostEqual(expected, 0.4)
        self.assertEqual(x.isna().mean(axis=1).median(), 0.0)
        a = f.availability_groups(x, y, 1)
        x.iloc[cal] = np.nan
        self.assertEqual(x.isna().mean(axis=1).median(), 0.8)
        b = f.availability_groups(x, y, 1)
        self.assertEqual(a[2], expected)
        self.assertEqual(b[2], expected)
        self.assertEqual(a[1:], b[1:])
        self.assertTrue(np.array_equal(a[0], b[0]))

    @staticmethod
    def report_writers():
        return (
            (summary.export, summary.EXPORT_NAMES),
            (lambda data, out: f.export(data, {}, out), f.EXPORT_NAMES),
        )

    def test_report_table_contract(self):
        for writer, names in self.report_writers():
            with tempfile.TemporaryDirectory() as td:
                target = Path(td) / "out"
                table = pd.DataFrame({"a": [1]})
                required = dict.fromkeys(names, table)
                partial = dict.fromkeys(names[1:], table)
                invalid = [partial]
                for unexpected in ("unknown", "another/name", str(Path(td) / "other")):
                    invalid.append({**required, unexpected: table})
                    invalid.append({**partial, unexpected: table})
                for payload in invalid:
                    with (
                        patch.object(table, "to_csv") as write,
                        self.assertRaisesRegex(
                            ValueError, "^unexpected export tables$"
                        ),
                    ):
                        writer(payload, target)
                    write.assert_not_called()
                    self.assertEqual(list(Path(td).iterdir()), [])

    def test_staged_reports_and_retry(self):
        self.check_staged_reports_and_retry()

    def check_staged_reports_and_retry(self):
        good = pd.DataFrame({"a": [1]})
        bad = pd.DataFrame({"a": [2]})
        for writer, names in self.report_writers():
            with self.subTest(writer=writer), tempfile.TemporaryDirectory() as td:
                out = Path(td) / "output"
                tables = dict.fromkeys(names, good)
                tables[names[1]] = bad
                with (
                    patch.object(bad, "to_csv", side_effect=OSError("disk full")),
                    self.assertRaisesRegex(OSError, "disk full"),
                ):
                    writer(tables, out)
                self.assertEqual(list(Path(td).iterdir()), [])
                limit = publication_limit(td)
                if limit is not None:
                    with self.publication_error(limit) as caught:
                        writer(tables, out)
                    self.check_limitation(limit, caught.exception)
                    self.assertEqual(list(Path(td).iterdir()), [])
                    continue
                writer(tables, out)
                for name, table in tables.items():
                    pd.testing.assert_frame_equal(
                        pd.read_csv(out / f"{name}.csv"), table
                    )
                with self.assertRaisesRegex(ValueError, "^use new folder$"):
                    writer(tables, out)
                self.assertTrue((out / f"{names[0]}.csv").is_file())

    def test_preserve_concurrent_report(self):
        self.check_preserve_concurrent_report()

    def check_preserve_concurrent_report(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "report"
            limit = publication_limit(td)
            with (
                self.publication_error(limit) as caught,
                s.stage_report(out) as stage,
            ):
                (stage / "sample.csv").write_bytes(b"new")
                out.mkdir()
                (out / "sample.csv").write_bytes(b"other")
            self.check_limitation(limit, caught.exception)
            self.assertEqual((out / "sample.csv").read_bytes(), b"other")

    def test_protect_empty_destination_at_publication(self):
        self.check_protect_empty_destination_at_publication()

    def check_protect_empty_destination_at_publication(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "report"
            limit = publication_limit(td)
            with (
                self.publication_error(limit) as caught,
                s.stage_report(out) as stage,
            ):
                (stage / "sample.csv").write_bytes(b"new")
                out.mkdir()
                original = out.stat().st_ino
            self.check_limitation(limit, caught.exception)
            self.assertEqual(out.stat().st_ino, original)
            self.assertEqual(list(out.iterdir()), [])
            self.assertEqual(list(Path(td).iterdir()), [out])

    def test_same_budget_but_invalid_ranks(self):
        ids = np.arange(1, 101)
        broken = ids.copy()
        broken[-1] = 99
        with self.assertRaisesRegex(ValueError, "rank permutation"):
            s.compare(ids <= 10, broken, ids)
        with self.assertRaisesRegex(ValueError, "rank tie"):
            s.rank(np.ones(100), ids, np.zeros(99))

    def test_no_eligible_sensor(self):
        a = np.full((100, 3), np.nan)
        with self.assertRaisesRegex(ValueError, "no eligible"):
            f.sensor_test(a, a, 2)

    def test_incomplete_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "COMPLETE").write_bytes(b"")
            with self.assertRaisesRegex(ValueError, "primary versions"):
                summary.summarize(tmp)


class Evidence(unittest.TestCase):
    root: Path
    archive: Path

    def test_mutated_results(self):
        original = self.root / "results"
        d = pd.read_csv(original / "paired.csv")
        g = pd.read_csv(original / "gates.csv")
        r = pd.read_csv(original / "rf_check.csv")
        rf = d[d.method == "rf"].index[0]
        ctl = d[d.method == "shuffle_group_00"].index[0]
        altered = {
            "missing control": d.drop(index=ctl),
            "missing rf": d.drop(index=rf),
            "duplicated rf": pd.concat([d, d.loc[[rf]]]),
            "method name": d.replace({"method": {"drift": "other"}}),
            "phase": d.replace({"phase": {"early": "later"}}),
        }
        for name, bad in altered.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                with self.assertRaises(ValueError):
                    s.check_cells(bad, g, r)
                target = Path(tmp) / "results"
                shutil.copytree(original, target)
                bad.to_csv(target / "paired.csv", index=False)
                with self.assertRaisesRegex(ValueError, "paired.csv"):
                    summary.summarize(target)
                with self.assertRaisesRegex(ValueError, "paired.csv"):
                    f.main(self.archive, target, Path(tmp) / "supplement")

    def test_primary_table_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "results"
            shutil.copytree(self.root / "results", target)
            for name in s.PRIMARY:
                path = target / (name + ".csv")
                original = path.read_bytes()
                path.write_bytes(original[:-1])
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, name):
                    summary.summarize(target)
                path.write_bytes(original)

    def test_missing_pair(self):
        d, g, r = [
            pd.read_csv(self.root / "results" / (k + ".csv"))
            for k in ("paired", "gates", "rf_check")
        ]
        s.check_cells(d, g, r)
        for v in [(d.iloc[:-1], g, r), (d, g.iloc[:-1], r), (d, g, r.iloc[:-1])]:
            with self.assertRaises(ValueError):
                s.check_cells(*v)
        d.loc[d.index[0], "seed"] = 0
        with self.assertRaises(ValueError):
            s.check_cells(d, g, r)

    def test_reconcile(self):
        stat = summary.summarize(self.root / "results")
        # Frozen expectations from the development run before this review.
        expected = pd.DataFrame(
            [
                ["drift", 1, 1, 3, 6, 0, 0, np.nan, "HOLD"],
                ["experts", 3, 1, 1, 3, 0, 1, 0.0, "HOLD"],
            ],
            columns=[
                "method",
                "phase_wins",
                "phase_ties",
                "phase_losses",
                "seed_phase_losses",
                "lags_above_random",
                "lags_robust",
                "pooled_wins",
                "decision",
            ],
        )
        pd.testing.assert_frame_equal(
            stat["screen"].reset_index(drop=True), expected, check_exact=True
        )
        self.assertEqual(
            set(stat),
            {"by_lag", "by_seed", "by_phase", "by_phase_seed", "controls", "screen"},
        )
        for k, v in stat.items():
            stored = pd.read_csv(self.root / "summary" / (k + ".csv"))
            current = pd.read_csv(
                io.StringIO(v.to_csv(index=False, float_format="%.8f"))
            )
            pd.testing.assert_frame_equal(stored, current)
        m = pd.read_csv(self.root / "results" / "misses.csv")
        self.assertTrue((m["near"] + m.middle + m.deep == m.miss_all).all())
        self.assertTrue((m.all_hit + m.partial + m.miss_all == m.fail).all())
        o = pd.read_csv(self.root / "results" / "overlap.csv")
        for lag in s.LAGS:
            self.assertEqual(
                int(o.loc[o["miss_" + str(lag)] == 1, "failures"].sum()),
                int(m.loc[(m.phase == "later") & (m.lag == lag), "miss_all"].sum()),
            )
        self.assertEqual(o.failures.sum(), 13)

    def test_supplement(self):
        d = pd.read_csv(self.root / "supplement" / "comparisons.csv")
        m = pd.read_csv(self.root / "supplement" / "matched.csv")
        self.assertEqual(len(d), 22 * 46)
        self.assertEqual(len(m), 6)
        f.check_roster(d, m)
        self.assertEqual(set(m.method), {"ungated_experts", "mask"})
        self.assertEqual(set(m.lag), {0, 7, 30})
        renamed = m.replace({"method": {"mask": "unknown"}})
        for bad in (renamed, pd.concat([m.iloc[:-1], m.iloc[:1]])):
            with self.assertRaisesRegex(ValueError, "matched roster"):
                f.check_roster(d, bad)
        with self.assertRaisesRegex(ValueError, "comparison roster"):
            f.check_roster(d.replace({"method": {"mask": "unknown"}}), m)
        self.assertTrue(d.groupby(["start", "lag"]).method.nunique().eq(46).all())
        self.assertTrue((d.hits - d.pooled == d.gained - d.lost).all())
        for r in m.itertuples():
            a = d[d.lag == r.lag]
            prefix = {"ungated_experts": "km_random_", "mask": "mask_random_"}[r.method]
            w = a[a.method.str.startswith(prefix)].groupby("method").hits.sum()
            self.assertEqual(len(w), 20)
            self.assertEqual(int(a[a.method == r.method].hits.sum()), r.hits)
            self.assertAlmostEqual(w.mean(), r.matched_mean)
            self.assertAlmostEqual(w.quantile(0.95), r.matched_p95)
            self.assertEqual((w >= r.hits).sum(), r.random_ge)

    def test_alarm_and_fallback(self):
        d = pd.read_csv(self.root / "results" / "paired.csv")
        g = pd.read_csv(self.root / "results" / "gates.csv")
        self.assertTrue(g.alarm.all())
        self.assertFalse(g.active.any())
        cols = ["start", "lag", "seed", "hits", "gained", "lost", "swapped"]
        for a, b in [("experts", "pooled"), ("drift", "ungated_shift")]:
            self.assertTrue(
                d.loc[d.method == a, cols]
                .reset_index(drop=True)
                .equals(d.loc[d.method == b, cols].reset_index(drop=True))
            )
        diag = pd.read_csv(self.root / "supplement" / "diagnostics.csv")
        self.assertEqual(len(diag), 22)
        self.assertEqual(diag.mask_active.sum(), 17)
        self.assertEqual(diag.kmeans_smaller.eq(7).sum(), 19)
        self.assertTrue((diag.lower + diag.higher == g.train_fail).all())

    def test_control_semantics(self):
        r = pd.read_csv(self.root / "results" / "rf_check.csv")
        b = pd.read_csv(s.HERE / "rf_saved.csv")
        both = r.merge(b, on=["start", "lag", "seed", "phase"], validate="one_to_one")
        self.assertEqual(len(both), 66)
        self.assertTrue((both.rf == both.hits).all())
        self.assertTrue((both.ap_x - both.ap_y).abs().max() < 5.6e-10)
        self.assertEqual(both.groupby("lag").rf.sum().tolist(), [23, 23, 6])
        m = pd.read_csv(self.root / "results" / "misses.csv")
        self.assertEqual(m.groupby("lag").fail.sum().tolist(), [40, 40, 13])
        self.assertEqual(m.groupby("lag").miss_all.sum().tolist(), [27, 27, 8])

    def test_tail_quarantine(self):
        with zipfile.ZipFile(
            io.BytesIO(s.checked(self.archive, s.ARCH, 3 * 1024**2))
        ) as z:
            meta = z.read("secom_labels.data").splitlines()
            lines = z.read("secom.data").splitlines()
        x, t, y, ids = s.subset(meta, lines)
        remaining = set(range(1567)) - set(ids)
        self.assertEqual(len(remaining), 392)
        for i in remaining:
            meta[i] = b"ignored " + meta[i].split(maxsplit=1)[1]
            lines[i] = b"unparseable"
        xx, tt, yy, ii = s.subset(meta, lines)
        self.assertTrue(
            x.equals(xx)
            and t.equals(tt)
            and np.array_equal(y, yy)
            and np.array_equal(ids, ii)
        )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    modes.add_parser("synthetic")
    replay = modes.add_parser("replay")
    replay.add_argument("archive", type=Path)
    replay.add_argument("root", type=Path)
    args = cli.parse_args()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Synthetic)
    if args.mode == "replay":
        Evidence.root, Evidence.archive = args.root, args.archive
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Evidence))
    return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
