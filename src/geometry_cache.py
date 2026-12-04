"""GSC V1: per-job, bounded geometry memoization; no persistent cache."""
from collections import OrderedDict
from time import perf_counter
import math
import shapely
import toolpath


def _key(A):
    # Full normalized WKB, not a rounded hash; preserve precision model and XY location.
    return (float(shapely.get_precision(A)), shapely.normalize(A).wkb)


def build_paths(layers, n, need, for_paths, *, near=False, max_entries=128):
    """Return baseline-format path cache and instrumentation. All settings fixed per call."""
    if max_entries < 1:
        raise ValueError('max_entries must be positive')
    need = set(need)
    out = {t: {} for t in need}
    anchors = OrderedDict()
    stats = dict(layers=0, exact=0, near=0, generated=0, near_test=0,
                 rejected=0, evicted=0, key_s=0., near_s=0., generate_s=0.)
    for k in range(n):
        A = for_paths(layers[k])
        if A.is_empty:
            continue
        stats['layers'] += 1
        start = perf_counter()
        key = _key(A)
        entry = anchors.get(key)
        stats['key_s'] += perf_counter() - start
        if entry is not None:
            anchors.move_to_end(key)
            got = entry['got']
            stats['exact'] += 1
        else:
            got = None
            if near and anchors and A.area > 0:
                start = perf_counter()
                # Cheap filter, then test only the nearest original generated anchor.
                # No chain reuse: a near hit is never inserted as a new anchor.
                bounds = A.bounds
                area = A.area
                candidates = []
                for a in anchors.values():
                    rel = abs(a['area'] - area) / area
                    shift = max(abs(x-y) for x,y in zip(bounds, a['bounds']))
                    if rel < .005 and shift <= .5:
                        candidates.append((rel + shift / max(math.sqrt(area), 1.), a))
                if candidates:
                    a = min(candidates, key=lambda x:x[0])[1]
                    stats['near_test'] += 1
                    try:
                        if A.symmetric_difference(a['geom']).area / area < .005:
                            checked = {}
                            for t in sorted(need):
                                paths, _ = a['got'][t]
                                if t not in a['footprints']:
                                    a['footprints'][t] = toolpath.deposit(paths)
                                D = a['footprints'][t]
                                inter = A.intersection(D).area
                                union = area + D.area - inter
                                sc = {'iou': inter/union if union else 0.,
                                      'coverage': inter/area, 'overfill': (D.area-inter)/area}
                                if toolpath.meets(sc):
                                    checked[t] = (paths, sc['iou'])
                            if len(checked) == len(need):
                                got = checked
                    except shapely.errors.GEOSException:
                        pass
                    if got is None:
                        stats['rejected'] += 1
                stats['near_s'] += perf_counter() - start
            if got is not None:
                stats['near'] += 1
            else:
                start = perf_counter()
                got = {}
                if need == {'sp', 'ring'}:
                    (p1,s1,_),(p2,s2,_) = toolpath.best_paths(A, spiral=True, both=True)
                    got = {'sp': (p1,s1['iou']), 'ring': (p2,s2['iou'])}
                else:
                    for t in sorted(need):
                        p,sc,_ = toolpath.best_paths(A, spiral=(t == 'sp'))
                        got[t] = (p,sc['iou'])
                stats['generate_s'] += perf_counter()-start
                stats['generated'] += 1
                anchors[key] = dict(geom=A, area=A.area, bounds=A.bounds, got=got, footprints={})
                if len(anchors) > max_entries:
                    anchors.popitem(last=False)
                    stats['evicted'] += 1
        # Isolate per-layer arrays from potential scheduler mutations.
        for t in need:
            paths, iou = got[t]
            out[t][k] = ([p.copy() for p in paths], iou)
    return out, stats
