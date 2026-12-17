"""MBR-G: greedy disjoint residual-packing bound over ALL naturally cached subsets, checked once
just before a state would be expanded (cheapest exact placement). Active after non-tightening
world-local updates. Validity: residual packing (bounds_check.py) with cache times t' <= t or
deadline slack. The scan over cached entries is the indexing cost and is charged in full."""
import os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, '../phase123')]
from mbr import MBR, INF, EPS
NONMONO = ('outcome', 'wait', 'viability')
class MBRG(MBR):
    def __init__(self, p, **kw):
        self.active = False; self.gsnap = None; self.g_checks = 0; self.g_prunes = 0
        super().__init__(p, **kw)
    def update(self, kind, s, w):
        tight = False
        if kind == 'wait': tight = self.o_wait[s][w] and not self.p.wait[s][w]
        elif kind == 'viability': tight = (self.p.actions[w] & ~self.o_actions[w]) == 0
        self.active = kind in NONMONO and not tight; self.gsnap = None
        MBR.update(self, kind, s, w)
        self.active = False
    def solve(self, b, t, ub):
        if self.active and ub < INF:
            c = self.c
            if self.gsnap is None:
                self.gsnap = sorted(((S, t2, v, S.bit_count()) for (S, t2), (v, _) in self.E.items() if 0 < v < INF),
                                    key=lambda z: -z[2] * z[3])
                self.dmax = max(c.delay)
            if not c.terminal(b) and (b, t) not in self.E:
                L0 = self.lb(b, t)
                if L0 <= ub + EPS:
                    adm = [c.cost[x] for x in range(c.m) if t + c.delay[x] <= c.D and not (b & ~c.safe[x])
                           and (b & c.pos[x]) and (b & ~c.pos[x])]
                    if adm:
                        c0 = min(adm); nb = b.bit_count(); g = nb * c0; used = 0; D = c.D; dm = self.dmax
                        self.g_checks += 1
                        for S, t2, v, k in self.gsnap:
                            if v <= c0: continue
                            if S & ~b or S == b or S & used: continue
                            if t2 <= t or t2 + (k - 1) * dm <= D:
                                used |= S; g += k * (v - c0)
                        bv = g / nb
                        if bv > ub + EPS:
                            self.g_prunes += 1
                            self.L[(b, t)] = max(self.L.get((b, t), 0.0), bv)
                            return bv
        return super().solve(b, t, ub)
