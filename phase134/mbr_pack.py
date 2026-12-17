"""FPR items 2/3/6 on NATURAL caches: residual-packing bounds from the old optimal sub-policy.

After a non-tightening world-local update at w (outcome change, safety loosening, non-shrinking
change of A(w)), MBR discards every old exact entry (B,t) with w in B. Its old optimal sub-policy
still leaves w-free descendants S_1..S_k (pairwise disjoint subsets of B), which are unaffected
(Lemma 1) and exact in the new model at their cached times t_i >= t.

Residual packing (verified exhaustively in bounds_check.py):
    F'(B,t) >= |B| c0 + sum_i max(0, F'(S_i,t) - |S_i| c0),
with c0 the minimum cost of a test admissible and splitting at (B,t) in the new model.
Because t_i >= t, F'(S_i,t_i) is a valid input only if the deadline cannot bind from (S_i,t_i):
    t_i + (|S_i|-1) * max_delay <= D   =>   V'(S_i,t) = V'(S_i,t_i)  for all t <= t_i.
Disjoint families need no LP (packing with lambda = 1 is optimal for disjoint sets).
"""
import os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, '../phase123')]
from mbr import MBR, MBRH, Compiled, INF

NONMONO = ('outcome', 'wait', 'viability')

class _PackMixin:
    def _init_pack(self):
        self.extraL = {}
        self.pstats = dict(discarded=0, with_family=0, bounded=0, raised_over_h=0, fam_sizes=0)

    def lb(self, b, t):
        v = super().lb(b, t)
        e = self.extraL.get((b, t))
        if e is not None and e > v:
            return e
        return v

    def _pack_bounds(self, kind, s, w):
        """compute bounds for old exact entries containing w, using the OLD cache and compiled model."""
        p = self.p; oc = self.c; nc = Compiled(p)
        bitw = 1 << w; E = self.E
        dmax = max(nc.delay) if nc.m else 0
        out = {}
        for (B, t), (v, s0) in E.items():
            if not (B & bitw) or v == INF or v == 0.0 or s0 < 0:
                continue
            self.pstats['discarded'] += 1
            if nc.terminal(B):
                continue
            adm = [nc.cost[x] for x in range(nc.m) if t + nc.delay[x] <= nc.D and not (B & ~nc.safe[x])
                   and (B & nc.pos[x]) and (B & ~nc.pos[x])]
            if not adm:
                out[(B, t)] = INF; self.pstats['bounded'] += 1; continue
            c0 = min(adm); nb = B.bit_count()
            # walk old sub-policy, collect maximal w-free descendants with deadline slack
            fam = []; stack = [(B, t)]
            while stack:
                X, tx = stack.pop()
                e = E.get((X, tx))
                if e is None or e[1] < 0:
                    continue
                sx = e[1]; x = X & oc.pos[sx]; t2 = tx + oc.delay[sx]
                for z in (x, X ^ x):
                    if z & bitw:
                        if not oc.terminal(z):
                            stack.append((z, t2))
                    else:
                        if oc.terminal(z):
                            continue                      # F = 0, contributes nothing
                        ez = E.get((z, t2))
                        if ez is None or ez[0] == INF:
                            continue
                        if t2 + (z.bit_count() - 1) * dmax <= nc.D:
                            fam.append(z.bit_count() * ez[0] - z.bit_count() * c0)
            if fam:
                self.pstats['with_family'] += 1; self.pstats['fam_sizes'] += len(fam)
            tot = nb * c0 + sum(a for a in fam if a > 0)
            out[(B, t)] = tot / nb
            self.pstats['bounded'] += 1
        return out

    def _pre(self, kind, s, w):
        self.extraL = {}
        if kind in NONMONO:
            tight = False
            if kind == 'wait':
                tight = self.o_wait[s][w] and not self.p.wait[s][w]
            elif kind == 'viability':
                tight = (self.p.actions[w] & ~self.o_actions[w]) == 0
            if not tight:
                self._pending = self._pack_bounds(kind, s, w)
                return
        self._pending = {}

class MBRPack(_PackMixin, MBR):
    def __init__(self, p, **kw):
        self._init_pack(); self._pending = {}
        super().__init__(p, **kw)
    def update(self, kind, s, w):
        self._pre(kind, s, w)
        # install after MBR rebuilds its caches but before it solves: via lb() lookup
        self.extraL = self._pending
        MBR.update(self, kind, s, w)

class MBRPackH(_PackMixin, MBRH):
    def __init__(self, p, **kw):
        self._init_pack(); self._pending = {}
        super().__init__(p, **kw)
    def update(self, kind, s, w):
        self._pre(kind, s, w)
        self.extraL = self._pending
        MBRH.update(self, kind, s, w)
