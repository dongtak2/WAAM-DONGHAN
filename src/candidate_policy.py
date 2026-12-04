"""V5.1 baseline-first candidate/policy co-search. Estimates are soft gates."""
import math

RESERVE_S = 8.0
SAFETY = 1.25


def search(names, only, trial, plan, remaining, checks_left, n, priority, allow_caps):
    # Keys are (original variant, completion weight). Complete trajectories only.
    names = list(dict.fromkeys(names))
    base = [(v, 0) for v in names]
    caps = [(v, 1) for v in names] if allow_caps else []
    rank = {v: i for i, v in enumerate(names)}
    trials, full, events = {}, {}, []
    stats = {}
    def pilot(k):
        value, elapsed, checks = trial(k, only)
        trials[k] = value
        stats[k] = (elapsed, checks)
    def order(k):
        return (round(trials.get(k, math.inf), 6),
                priority.index(k[0]) if k[0] in priority else len(priority), rank[k[0]], k[1])
    def affordable(t, c):
        return remaining() > RESERVE_S + SAFETY * t and checks_left() >= SAFETY * c
    if only is not None and len(base) > 1:
        for k in base:
            pilot(k)
        base.sort(key=order)
    best, kept = None, None
    def attempt(k, bound, must=False):
        nonlocal best, kept
        r = plan(k, bound, must)
        if r is None:
            events.append(f"plan {k[0]} weight={k[1]} incomplete")
            return False
        full[k] = r[0]
        accepted = kept is None or r[0] < kept[0] - 1e-6
        if accepted:
            best, kept = k, r
        events.append(f"plan {k[0]} weight={k[1]} makespan={r[0]:.3f} accepted={int(accepted)}")
        return True
    # Do not spend extra policy pilot time before the first full baseline.
    for k in base:
        if attempt(k, None, True):
            break
    if kept is None:
        raise RuntimeError("ACPC could not construct a complete baseline")
    seed = best
    events.append(f"seed={seed[0]} weight=0 makespan={kept[0]:.3f}")
    if only is None:
        # Small models: no sampling or heuristic makespan prune.
        for k in base + caps:
            if k in full:
                continue
            if remaining() <= RESERVE_S or checks_left() <= 0:
                break
            attempt(k, None)
    else:
        # Use sampled
        # challenger costs as conservative admission estimates, not hard bounds.
        todo = [k for k in base if k not in full]
        if trials:
            lo = min(trials.values())
            todo = [k for k in todo if trials[k] <= lo * 1.10]
        for k in caps:
            ref = (k[0], 0)
            if ref not in stats:
                # Single explicit variant: pilot only if ample time remains.
                if not affordable(20.0, 2000):
                    events.append(f"skip pilot {k[0]} weight=1 reserve")
                    continue
                pilot(ref)
            pt, pc = stats[ref]
            if not affordable(pt * (1 + n / max(1, len(only))), pc * (1 + n / max(1, len(only)))):
                events.append(f"skip pilot {k[0]} weight=1 reserve")
                continue
            pilot(k)
            todo.append(k)
        todo.sort(key=order)
        for k in todo:
            if remaining() <= RESERVE_S or checks_left() <= 0:
                break
            # Do not force all alternatives to finish; original planner handles
            # time/check limits and incumbent pruning. No extra lookahead shrink.
            attempt(k, kept[0])
    events.append(f"final={best[0]} weight={best[1]} makespan={kept[0]:.3f} completed={len(full)}")
    return best, kept, trials, full, events
