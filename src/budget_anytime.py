"""V2 experimental budget-aware seed/refinement selection, per job."""
from time import perf_counter


def search(names, only, trial, plan, remaining, n, priority, relaxed, *, clock=perf_counter):
    """Return baseline-format selection plus diagnostics. All accepted plans are complete.

    Time forecasts are heuristics, not deadline guarantees. plan() retains original
    reach/collision checks, first-plan fallback and subsequent stop behavior.
    """
    names = list(names)
    rank = {nm: i for i, nm in enumerate(names)}
    pri = {nm: i for i, nm in enumerate(priority)}
    trials, elapsed, full = {}, {}, {}
    events = []
    # Keep at least a heuristic 60 s reserve before starting another pilot.
    # A running pilot is not interruptible; its actual time can exceed this reserve.
    if only is not None and len(names) > 1:
        for nm in names:
            if remaining() <= 60.0:
                break
            t = clock()
            trials[nm] = trial(nm, only)
            elapsed[nm] = max(clock() - t, 1e-6)
    order = sorted(trials, key=lambda nm: (round(trials[nm], 6), pri.get(nm, len(pri)), rank[nm]))
    order += [nm for nm in names if nm not in trials]
    seed = order[0]
    left = remaining()
    # Estimate by sampled layer count; representative-layer bias is possible.
    est = elapsed[seed] * n / max(len(only), 1) if seed in elapsed else None
    if left == float('inf'):
        la = None
    elif est is not None:
        la = None if est <= 0.65 * left else (12 if est <= 1.3 * left else 6)
    else:
        la = 12 if left > 60 else 6
    events.append(f'seed={seed} lookahead={la if la is not None else "default"} left_s={left:.1f} estimate_s={est if est is not None else "NA"} pilots={len(trials)}/{len(names)}')
    result = plan(seed, None, True, seed_lookahead=la)
    if result is None:
        # Same first-complete-plan fallback policy as B0; no partial plan is returned.
        for nm in order[1:]:
            result = plan(nm, None, True, seed_lookahead=la)
            if result is not None:
                seed = nm
                break
    if result is None:
        raise RuntimeError('V2: no complete initial trajectory')
    best, kept = seed, result
    seed_mk = float(result[0])
    full[seed] = seed_mk
    seed_modified = la is not None or bool(relaxed.get(seed))
    retained_seed = True
    events.append(f'initial={seed} makespan={seed_mk:.6f} modified={int(seed_modified)} left_s={remaining():.1f}')
    # Re-evaluate a reduced-fidelity seed at original settings when time permits.
    # Then try the other candidates; only full, strictly better plans are accepted.
    for nm in order:
        if nm == seed and not seed_modified:
            continue
        if remaining() <= 5.0:
            events.append('refine_stop=reserve')
            break
        r = plan(nm, kept[0])
        if r is None:
            events.append(f'refine={nm} stopped=1')
            continue
        full[nm] = min(full.get(nm, float('inf')), float(r[0]))
        accept = r[0] < kept[0]
        events.append(f'refine={nm} makespan={r[0]:.6f} accepted={int(accept)}')
        if accept:
            best, kept = nm, r
            retained_seed = False
    skip_ls = retained_seed and seed_modified
    events.append(f'final={best} makespan={kept[0]:.6f} seed_retained={int(retained_seed)} skip_ls={int(skip_ls)}')
    return best, kept, trials, full, only, events, skip_ls
