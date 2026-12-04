"""Experimental layer-to-layer recipe prediction. Never reuse coordinates here.
Original full generator remains fallback. Geometry gates are not optimality bounds.
"""
from __future__ import annotations
import re
import shapely
import toolpath as tp

REFRESH = 8
MAX_DIFF = 0.08
LENGTH_SLACK = 0.003
QUALITY_SLACK = 0.001


def generate_recipe(A, name, tag):
    m = re.fullmatch(r'linked([0-9.]+)(round|mitre)\+medial', name)
    if m and tag == 'sp':
        step, join = float(m[1]), m[2]
        if step not in [tp.W*r for r in tp.STEP_RATIOS]:
            return None
        P = tp.link_rings(tp.concentric(A, step, join=join), step)
    elif name == f'mitre{tp.main_step()}+medial':
        P = tp.concentric(A, tp.main_step(), join='mitre')
    else:
        return None
    if not P:
        return None
    P = tp._gap_medial(A, P)
    if not P:
        return None
    sc = tp.score(A, P)
    if not tp.meets(sc):
        return None
    return tp._no_dots(A, (P, sc, name))


def build_paths(layers, n, need, reuse=False, reuse_diff=0.005):
    out = {t: {} for t in need}
    anchors = {}  # per path type: (layer, original shape, name, score)
    prev, prevA = None, None
    stats = dict(reused=0, full_calls=0, full_paths=0, attempts=0, accepted=0,
                 rejected=0, refresh=0, unsupported=0, shape_skip=0)
    for k in range(n):
        A = layers[k]
        if A.is_empty:
            continue
        got = {}
        if reuse and prev is not None and A.symmetric_difference(prevA).area / max(A.area, 1e-9) < reuse_diff:
            for t in sorted(need):
                sc = tp.score(A, prev[t])
                if tp.meets(sc):
                    got[t] = (prev[t], sc['iou'])
                    stats['reused'] += 1
        todo = need - set(got)
        if todo == {'sp', 'ring'}:
            # Preserve existing shared search; no policy prediction in this case.
            results = dict(zip(('sp','ring'), tp.best_paths(A, spiral=True, both=True)))
            stats['full_calls'] += 1
            stats['full_paths'] += 2
        else:
            results = {}
            for t in sorted(todo):
                res = None
                anchor = anchors.get(t)
                if anchor is not None:
                    idx, B, name, old = anchor
                    if k - idx >= REFRESH:
                        stats['refresh'] += 1
                    elif A.symmetric_difference(B).area / max(A.area, 1e-9) > MAX_DIFF:
                        stats['shape_skip'] += 1
                    elif name == f'mitre{tp.main_step()}+medial' or (t == 'sp' and re.fullmatch(r'linked[0-9.]+(?:round|mitre)\+medial', name)):
                        stats['attempts'] += 1
                        try:
                            trial = generate_recipe(A, name, t)
                            if trial is not None:
                                _, sc, _ = trial
                                limit = old['length'] * A.area / max(B.area, 1e-9) * (1+LENGTH_SLACK)
                                if (tp.meets(sc) and sc['length'] <= limit and sc['pieces'] <= old['pieces']
                                    and sc['iou'] >= old['iou'] - QUALITY_SLACK
                                    and sc['coverage'] >= old['coverage'] - QUALITY_SLACK
                                    and sc['overfill'] <= old['overfill'] + QUALITY_SLACK):
                                    res = trial
                        except shapely.errors.GEOSException:
                            pass
                        if res is not None:
                            stats['accepted'] += 1
                        else:
                            stats['rejected'] += 1
                    else:
                        stats['unsupported'] += 1
                if res is not None:
                    P, sc, _ = res
                    got[t] = (P, sc['iou'])
                else:
                    results[t] = tp.best_paths(A, spiral=(t=='sp'))
                    stats['full_calls'] += 1
                    stats['full_paths'] += 1
        for t, (P, sc, name) in results.items():
            got[t] = (P, sc['iou'])
            if tp.meets(sc):
                anchors[t] = (k, A, name, sc.copy())
            else:
                anchors.pop(t, None)
        for t in need:
            out[t][k] = got[t]
        prev, prevA = {t: got[t][0] for t in need}, A
    return out, stats
