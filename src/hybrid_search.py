"""Budget-aware candidate/policy search. All cost projections are heuristics."""
import math
RESERVE = 12.0
SAFETY = 1.15


def search(names, only, trial, plan, remaining, checks_left, n, priority, allow_caps, costs,
           allocation=False, refine_available=lambda: False, geometry_heavy=False):
    names = list(dict.fromkeys(names))
    base = [(v, 0) for v in names]
    caps = [(v, 1) for v in names] if allow_caps else []
    rank = {v:i for i,v in enumerate(names)}
    trials, full, events, stats = {}, {}, [], {}
    best, kept = None, None
    def pilot(k):
        value, t, c = trial(k, only)
        trials[k], stats[k] = value, (t,c)
    def order(k):
        return (round(trials.get(k, math.inf),6), priority.index(k[0]) if k[0] in priority else len(priority),rank[k[0]],k[1])
    def affordable(t,c):
        return remaining() >= RESERVE + SAFETY*t and checks_left() >= SAFETY*c
    def attempt(k, bound, must=False):
        nonlocal best, kept
        r = plan(k,bound,must)
        if r is None:
            events.append(f"plan {k} incomplete")
            return False
        full[k] = r[0]
        accepted = kept is None or r[0] < kept[0]-1e-6
        if accepted:
            best,kept=k,r
        events.append(f"plan {k} makespan={r[0]:.3f} accepted={int(accepted)}")
        return True
    if only is not None and len(base)>1:
        # No extra policy pilots before a complete baseline. Preserve baseline ranking.
        for k in base:
            pilot(k)
        base.sort(key=order)
    for k in base:
        if attempt(k,None,True):
            break
    if kept is None:
        raise RuntimeError("Hybrid could not construct a complete baseline")
    seed=best
    events.append(f"seed={seed} makespan={kept[0]:.3f}")
    # A geometry-heavy job with indistinguishable baseline pilots and no eligible
    # refinement checkpoint has little evidence for another full candidate. This
    # is a conservative runtime heuristic, not proof that the candidates coincide.
    if (allocation and geometry_heavy and only is not None and len(trials) >= 2
            and all(math.isfinite(v) for v in trials.values())
            and max(trials.values())-min(trials.values()) <= 1e-6
            and not refine_available()):
        events.append("allocation geometry-heavy tied pilots; retain seed")
        events.append(f"final={best} makespan={kept[0]:.3f} completed={len(full)}")
        return best,kept,trials,full,events
    if only is None:
        for k in base+caps:
            if k in full: continue
            t,c=costs(seed)
            if not affordable(t,c):
                events.append(f"skip {k} admission small")
                continue
            attempt(k,None)
    else:
        # Prioritize a policy comparison on the completed candidate, because its actual
        # cost is known. Then evaluate the other candidates if affordable.
        todo = ([(seed[0],1)] if allow_caps else []) + [k for k in base if k!=seed]
        todo += [k for k in caps if k[0]!=seed[0]]
        for k in todo:
            ref=(k[0],0)
            if ref in full:
                t,c=costs(ref)
            elif ref in stats:
                t,c=stats[ref]
                t,c=t*n/max(1,len(only)),c*n/max(1,len(only))
                st,sc=costs(seed)
                if seed in stats:
                    pt,pc=stats[seed]
                    t=max(t,st*stats[ref][0]/max(pt,1e-6))
                    c=max(c,sc*stats[ref][1]/max(pc,1))
            else:
                t,c=costs(seed)
            if not affordable(t,c):
                events.append(f"skip {k} admission est_s={t:.2f} est_checks={c:.0f} left_s={remaining():.2f} left_checks={checks_left():.0f}")
                continue
            # After the seed policy comparison, protect suffix-refinement resources.
            # Reserve fractions of remaining resources rather than increasing budget.
            if allocation and k[0] != seed[0] and refine_available():
                rt = max(0.0, remaining()) * 0.60
                rc = max(0.0, checks_left()) * 0.75
                if (remaining() < RESERVE + SAFETY*t + rt
                        or checks_left() < SAFETY*c + rc):
                    events.append(f"skip {k} allocation reserve_s={rt:.2f} reserve_checks={rc:.0f} est_s={t:.2f} est_checks={c:.0f}")
                    continue
            # Original sample filter for alternative configurations, but always allow
            # the known seed policy comparison. No extra pilot for that comparison.
            if k[0]!=seed[0] and ref in trials and trials[ref]>min(trials.values())*1.10:
                events.append(f"skip {k} sample")
                continue
            attempt(k,kept[0])
    events.append(f"final={best} makespan={kept[0]:.3f} completed={len(full)}")
    return best,kept,trials,full,events
