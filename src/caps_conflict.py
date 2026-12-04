"""V3.2: cheap next-head interference surrogate; not a collision checker."""
from math import hypot
from collections import OrderedDict
import numpy as np

STATS = {"evaluated": 0, "positive": 0, "pair_hit": 0, "pair_miss": 0}


class HeadConflict:
    """One layer only. Geometry memoized by robot, piece and chunk IDs.

    Three arc-length samples per chunk; Cartesian pair fraction below the
    existing checker's arm-distance threshold. Windows ignore unknown future
    blocking and are approximations, not certified delays or safe trajectories.
    """
    def __init__(self, robots, required, distance, capacity=4096):
        self.robots = robots
        self.required = required
        self.distance = distance
        self.capacity = capacity
        self.shapes = {}
        self.pairs = OrderedDict()

    def shape(self, i, item):
        pid, ci, ch = item
        key = (i, pid, ci)
        if key not in self.shapes:
            xy = np.asarray(ch, dtype=float)[:, :2]
            lengths = np.r_[0.0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
            length = float(lengths[-1])
            at = np.array([0.0, 0.5, 1.0]) * length
            samples = np.column_stack([np.interp(at, lengths, xy[:, j]) for j in (0, 1)])
            self.shapes[key] = (samples, length)
        return key, self.shapes[key]

    def heads(self, queues, vd, travel_v, arc_on, lift):
        result = []
        for j, rb in enumerate(self.robots):
            if not queues[j]:
                continue
            item = queues[j][0]
            key, (samples, length) = self.shape(j, item)
            travel = hypot(float(rb.pos[0] - samples[0, 0]), float(rb.pos[1] - samples[0, 1])) / travel_v
            duration = length / vd + travel + arc_on + lift / travel_v
            result.append((j, key, samples, float(rb.t), float(rb.t + duration)))
        return result

    def fraction(self, i, key, samples, j, other_key, other_samples):
        pair = tuple(sorted((key, other_key)))
        if pair in self.pairs:
            STATS["pair_hit"] += 1
            self.pairs.move_to_end(pair)
            return self.pairs[pair]
        STATS["pair_miss"] += 1
        dist = self.distance(self.robots[i].base, np.repeat(samples, 3, axis=0),
                             self.robots[j].base, np.tile(other_samples, (3, 1)))
        risk = float(np.count_nonzero(dist < self.required)) / 9.0
        self.pairs[pair] = risk
        if len(self.pairs) > self.capacity:
            self.pairs.popitem(last=False)
        return risk

    def penalty(self, i, item, start, duration, heads):
        STATS["evaluated"] += 1
        end = start + duration
        cost = 0.0
        for j, other_key, other_samples, lo, hi in heads:
            if i == j:
                continue
            overlap = min(end, hi) - max(start, lo)
            if overlap <= 0:
                continue
            key, (samples, _) = self.shape(i, item)
            cost += overlap * self.fraction(i, key, samples, j, other_key, other_samples)
        if cost > 0:
            STATS["positive"] += 1
        return cost
