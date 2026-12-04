"""Experimental V4.1: choose a budget-feasible suffix and layer retries.
All timing/check estimates are heuristic, not hard guarantees.
"""
import math

SAFETY = 1.25
RESERVE_S = 5.0


def select_suffix(records, profile, checks_left, seconds_left, attempts):
    """records[k] = (checks, elapsed seconds); profile = (k, imbalance, checks)."""
    ranked = sorted((r for r in profile if r[1] > 1e-8 and r[0] in records),
                    key=lambda r: (-r[1] / max(1, r[2]), -r[1], r[0]))
    cap_c = math.inf if checks_left is None else max(0, checks_left)
    cap_t = math.inf if seconds_left is None else max(0, seconds_left - RESERVE_S)
    keys = sorted(records)
    for start, _, _ in ranked:
        suffix = [k for k in keys if k >= start]
        base_c = sum(records[k][0] for k in suffix)
        base_t = sum(records[k][1] for k in suffix)
        extra_c = records[start][0] * attempts
        extra_t = records[start][1] * attempts
        if SAFETY * (base_c + extra_c) > cap_c or SAFETY * (base_t + extra_t) > cap_t:
            continue
        targets = {start}
        for k, _, _ in ranked:
            if k <= start:
                continue
            c, t = records[k]
            if SAFETY * (base_c + extra_c + c * attempts) <= cap_c and SAFETY * (base_t + extra_t + t * attempts) <= cap_t:
                targets.add(k)
                extra_c += c * attempts
                extra_t += t * attempts
        return start, targets, base_c, extra_c, SAFETY * (base_t + extra_t)
    return None
