"""Offline binary64 ranking example with externally established inclusive bounds."""
import json
from math import isfinite


def finite_vector(values, length):
    """Accept only finite sequences of exactly representable built-in numbers."""
    if type(values) not in (list, tuple) or len(values) != length:
        return None
    out = []
    for x in values:
        if type(x) not in (float, int):
            return None
        try:
            value = float(x)
        except (ValueError, OverflowError):
            return None
        if not isfinite(value) or value != x:
            return None
        out.append(value)
    return out


def select(n, k, capacity, lower, upper, score, *, bounds_verified=False):
    """Return exact-reference indices conditionally on valid inclusive bounds.

    All reference scores must be finite binary64 values, consistent across
    callback batches. Every row's bounds (including unscored rows) must be
    established outside this function. Capacity counts attempted score rows,
    not FLOPs or latency. No partial ranking is returned on hold.
    """
    spent = 0
    cache = {}

    def result(status, reason, indices=None):
        return dict(status=status, reason=reason, indices=indices, fp64_count=spent)

    if (type(n) is not int or type(k) is not int or type(capacity) is not int
            or not 1 <= n <= 100000 or not 1 <= k <= n or capacity < 0
            or not callable(score)):
        return result("hold", "invalid_request")

    def evaluate(ids):
        nonlocal spent
        if spent + len(ids) > capacity:
            return False
        if not ids:
            return True
        spent += len(ids)
        try:
            values = finite_vector(score(tuple(ids)), len(ids))
        except Exception:
            return False
        if values is None:
            return False
        cache.update(zip(ids, values))
        return True

    def top():
        return sorted(cache, key=lambda i: (-cache[i], i))[:k]

    def fallback(reason):
        missing = [i for i in range(n) if i not in cache]
        if spent + len(missing) > capacity:
            return result("hold", reason + "_budget")
        if not evaluate(missing):
            return result("hold", "reference_unavailable")
        return result("full_reference", reason, top())

    if bounds_verified is not True:
        return fallback("bounds_unverified")
    lo, hi = finite_vector(lower, n), finite_vector(upper, n)
    if lo is None or hi is None or any(a > b for a, b in zip(lo, hi)):
        return fallback("bounds_invalid")
    threshold = sorted(lo, reverse=True)[k-1]
    candidates = [i for i in range(n) if hi[i] >= threshold]
    if len(candidates) < k:
        return fallback("candidate_contract")
    if len(candidates) > capacity:
        return result("hold", "candidate_budget")
    if not evaluate(candidates):
        return result("hold", "reference_unavailable")
    if any(not lo[i] <= cache[i] <= hi[i] for i in candidates):
        return fallback("bound_violation")
    return result("interval_reference", "verified_bounds_assumption", top())


def toy_example():
    """Fixed synthetic dyadic scores, not quantized model inference."""
    reference = [2.0625, 2.1875, 1.0, 0.5]
    step = 0.5
    codes = [round(s / step) for s in reference]
    # No clipping in this fixed example. The half-step bound is exact here.
    if any(not -127 <= q <= 127 for q in codes):
        raise ValueError("toy_example_clips")
    lo = [q * step - step / 2 for q in codes]
    hi = [q * step + step / 2 for q in codes]
    if not all(a <= s <= b for a, s, b in zip(lo, reference, hi)):
        raise ValueError("toy_bounds_invalid")

    def exact(ids):
        return [reference[i] for i in ids]

    return dict(
        codes=codes,
        quantized_top1=sorted(range(len(codes)), key=lambda i: (-codes[i], i))[:1],
        reference_top1=sorted(range(len(reference)), key=lambda i: (-reference[i], i))[:1],
        capacity_two=select(4, 1, 2, lo, hi, exact, bounds_verified=True),
        capacity_one=select(4, 1, 1, lo, hi, exact, bounds_verified=True),
    )


if __name__ == "__main__":
    print(json.dumps(toy_example(), indent=2))
