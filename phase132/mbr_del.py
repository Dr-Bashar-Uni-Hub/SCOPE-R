"""SCOPE-R Phase 132 - MBR with deletion bounds for non-monotone world-local updates (Option B).

Subset monotonicity of total cost (proved in the manuscript, Proposition 7):
    for S subset of B and any model,   |S| * V(S,t) <= |B| * V(B,t),
including V(S,t) = inf  =>  V(B,t) = inf.
Proof idea: restrict an optimal policy for B to S, skipping nodes that no longer split; leaves stay
terminal, admissibility (safety on subsets, deadline with earlier time stamps) is preserved, and
no path cost increases.

After a world-local update at hypothesis w, every state (S,t) with w not in S is unaffected
(Lemma 1) and is retained by MBR. Plain MBR discards states containing w when the update is not
tightening (outcome changes, safety loosening, non-shrinking changes of A(w)). MBRDel instead
derives, on demand, the lower bound
    V'(B,t) >= (|B|-1)/|B| * LB(B \\ {w}, t)
from the retained entry for B \\ {w} (exact value, stored lower bound, temporal dominance, or
heuristic). The bound is valid in the current model regardless of update history, so the search
contract (Lemma 7) and exactness (Theorem 2) are unaffected.
"""
import os, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '../phase123'))
from mbr import MBR, MBRH, INF  # noqa: E402

WORLD_LOCAL = ('outcome', 'wait', 'viability')


class _DelMixin:
    """Adds the deletion lower bound for the K most recently changed hypotheses."""
    K = 1

    def _init_del(self, K):
        self.K = K
        self.dmasks = []          # bit masks of recently changed hypotheses (most recent first)
        self.del_hits = 0         # times the deletion bound raised the lower bound

    def lb(self, b, t):
        v = super().lb(b, t)
        if v == INF or not self.dmasks:
            return v
        nb = None
        for dm in self.dmasks:
            if not (b & dm):
                continue
            s = b & ~dm
            if not s:
                continue
            if nb is None:
                nb = b.bit_count()
            vs = super().lb(s, t)          # valid lower bound on V(s,t): E, L, temporal, h
            if vs == INF:
                self.del_hits += 1
                return INF
            cand = vs * (nb - 1) / nb
            if cand > v + 1e-12:
                v = cand
                self.del_hits += 1
        return v

    def update(self, kind, s, w):
        super().update(kind, s, w)

    def _note(self, kind, w):
        if kind in WORLD_LOCAL:
            m = 1 << w
            self.dmasks = [m] + [x for x in self.dmasks if x != m]
            del self.dmasks[self.K:]


class MBRDel(_DelMixin, MBR):
    def __init__(self, p, K=1, **kw):
        self._init_del(K)
        super().__init__(p, **kw)

    def update(self, kind, s, w):
        self._note(kind, w)
        MBR.update(self, kind, s, w)


class MBRDelH(_DelMixin, MBRH):
    def __init__(self, p, K=1, **kw):
        self._init_del(K)
        super().__init__(p, **kw)

    def update(self, kind, s, w):
        self._note(kind, w)
        MBRH.update(self, kind, s, w)
