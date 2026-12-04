"""V4: rank sector-eligible layers by observed completion imbalance per check."""
import math


def layer_record(k, before, after, finish, checks, eligible):
    active = [i for i, (a, b) in enumerate(zip(before, after)) if b - a > 1e-8]
    if not eligible or len(active) < 2:
        return None
    f = [float(finish[i]) for i in active]
    slack = max(f) - sum(f) / len(f)
    return (int(k), max(0.0, slack), max(1, int(checks)))


def select(profile, available, attempts):
    """Greedy benefit/cost allocation, estimated cost; no model-id rules."""
    cap = float('inf') if available is None else max(0.0, float(available))
    ranked = sorted((x for x in profile if x[1] > 1e-8),
                    key=lambda x: (-x[1] / x[2], -x[1], x[0]))
    selected, spent = [], 0
    for k, slack, checks in ranked:
        estimate = checks * max(1, int(attempts))
        if spent + estimate <= cap:
            selected.append(k)
            spent += estimate
    return set(selected), spent, ranked
