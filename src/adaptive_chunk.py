"""V5.3: budgeted layer-wise chunk alternatives; estimates are heuristic."""
import math
SAFETY = 1.25
RESERVE_S = 8.0


def choose(records, profile, checks_left, seconds_left, base_chunk):
    # Long alternative first (cheaper); short alternative has conservative cost.
    alternatives = [(base_chunk * 1.25, 1.0), (base_chunk * .75, 1.6)]
    cap_c = math.inf if checks_left is None else max(0, checks_left) / SAFETY
    cap_t = math.inf if seconds_left is None else max(0, seconds_left - RESERVE_S) / SAFETY
    ranked = sorted((r for r in profile if r[0] in records and r[1] > 1e-8),
                    key=lambda r: (-r[1]/max(1,r[2]), -r[1], r[0]))
    best = None
    for start, _, _ in ranked:
        c = sum(v[0] for k,v in records.items() if k >= start)
        t = sum(v[1] for k,v in records.items() if k >= start)
        targets = {}
        potential = 0.0
        for j, (chunk, scale) in enumerate(alternatives):
            for k, slack, _ in ranked:
                if k < start or (j and k not in targets):
                    continue
                dc, dt = records[k]
                if c + dc*scale <= cap_c and t + dt*scale <= cap_t:
                    targets.setdefault(k, []).append(chunk)
                    c += dc*scale
                    t += dt*scale
                    potential += slack * (1 if j == 0 else .25)
        if not targets or start not in targets:
            continue
        score = (potential, -t, -c, start)
        if best is None or score > best[0]:
            best = (score, (start, targets, c*SAFETY, t*SAFETY))
    return None if best is None else best[1]
