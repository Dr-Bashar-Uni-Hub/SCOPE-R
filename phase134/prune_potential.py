"""Optimistic pruning potential of MBR-G / FPR-LP on natural caches.
For every state MBR expands after a world-local update (with its search budget ub), compute the greedy
disjoint residual bound (MBR-G) from the cache AS IT STOOD WHEN THE UPDATE'S SEARCH BEGAN, and count
expansions that the bound would have pruned (bound > ub), plus all expansions made beneath them.
Index cost is not charged, so this overestimates the achievable benefit."""
import sys, os, random, math, statistics as st
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H, os.path.join(H, '../phase123'), os.path.join(H, '../phase122/repro121')]
from mbr import MBR, INF, EPS
from gen_hard import Inst
from benchmark_portable import change
class Logged(MBR):
    def solve(self, b, t, ub):
        if self.logging and self.csnap is None:
            self.csnap = [(S, t2, v) for (S, t2), (v, _) in self.E.items() if v != INF and v > 0]
        e0 = self.expanded
        if self.logging: self.stack.append([b, t, ub, e0, None])
        v = super().solve(b, t, ub)
        if self.logging:
            fr = self.stack.pop(); fr[4] = self.expanded - e0
            if fr[4] > 0: self.rec.append(tuple(fr))
        return v
tot_exp = tot_pruned = tot_direct = 0
for n, m, seeds in ((20, 28, range(4)), (24, 36, range(3))):
    for seed in seeds:
        p = Inst(n, m, 132000 + seed, deadline=10); r = random.Random(seed + 7)
        M = Logged.__new__(Logged); M.logging = False; M.csnap = None; M.stack = []; M.rec = []; MBR.__init__(M, p)
        for step in range(24):
            kind = r.choice(['outcome'] * 3 + ['wait', 'viability']); s, w = change(p, r, kind)
            M.csnap = None; M.stack = []; M.rec = []; e0 = M.expanded
            M.logging = True; M.update(kind, s, w); M.logging = False
            tot_exp += M.expanded - e0
            c = M.c; dmax = max(c.delay); snap = M.csnap or []
            # outermost-first: a pruned state removes its whole subtree (sub-expansions recorded in fr[4])
            pruned_cover = []
            for (B, t, ub, e_start, sub) in sorted(M.rec, key=lambda z: z[3]):
                if any(a <= e_start < b_ for a, b_ in pruned_cover): continue
                if c.terminal(B) or ub == INF: continue
                adm = [c.cost[x] for x in range(c.m) if t + c.delay[x] <= c.D and not (B & ~c.safe[x]) and (B & c.pos[x]) and (B & ~c.pos[x])]
                if not adm: continue
                c0 = min(adm); nb = B.bit_count()
                fam = {}
                for S, t2, v in snap:
                    if S & B == S and S != B and (t2 <= t or t2 + (S.bit_count() - 1) * dmax <= c.D):
                        a = S.bit_count() * (v - c0)
                        if a > fam.get(S, 0): fam[S] = a
                used = 0; g = nb * c0
                for S, a in sorted(fam.items(), key=lambda z: -z[1]):
                    if not (S & used): used |= S; g += a
                if g / nb > ub + EPS:
                    tot_direct += 1; tot_pruned += sub; pruned_cover.append((e_start, e_start + sub))
print('world-local updates: total MBR expansions', tot_exp, '| expansions removable by MBR-G pruning (optimistic):',
      tot_pruned, '(%.1f%%)' % (100 * tot_pruned / tot_exp), '| pruning points', tot_direct)
