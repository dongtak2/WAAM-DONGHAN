"""Layer-local remaining-deposition priority; not a collision checker."""
import numpy as np

STATS = dict(layers=0, decisions=0, unequal=0, committed=0)


class RemainingWork:
    def __init__(self, queues, vd, chunk, weight):
        self.times = {}
        self.remaining = [0.0] * 3
        self.scale = float(chunk) / float(vd) * float(weight)
        for i, queue in queues.items():
            for pid, ci, ch in queue:
                xy = np.asarray(ch, dtype=float)[:, :2]
                duration = float(np.sum(np.hypot(*np.diff(xy, axis=0).T))) / vd
                self.times[i, pid, ci] = duration
                self.remaining[i] += duration
        STATS["layers"] += 1

    def penalties(self, queues):
        # Nonnegative, bounded priority cost keeps the existing robot-clock
        # lower-bound pruning valid; unchanged order within any given robot.
        active = [i for i in range(3) if queues[i]]
        largest = max((self.remaining[i] for i in active), default=0.0)
        p = [0.0] * 3
        if largest > 1e-9 and len(active) > 1:
            for i in active:
                p[i] = self.scale * max(0.0, min(1.0, 1.0 - self.remaining[i] / largest))
        STATS["decisions"] += 1
        STATS["unequal"] += int(max(p) > 1e-9)
        return p

    def commit(self, i, pid, ci):
        self.remaining[i] = max(0.0, self.remaining[i] - self.times.pop((i, pid, ci)))
        STATS["committed"] += 1
