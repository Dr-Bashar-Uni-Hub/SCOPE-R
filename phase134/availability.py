"""Upper-bound analysis for MBR-R / MBR-G / FPR-LP on natural caches (FPR items 3, 6, 7).
For every state MBR expands after a world-local update, take ALL cached exact entries (S,t') with
S a proper subset of B and either t' <= t or deadline slack from (S,t'); compute
  best single residual bound (MBR-R), greedy disjoint (MBR-G), LP-optimal fractional packing (FPR-LP),
and the dual ceiling, and compare with the heuristic h(B,t) and the exact new value.
No indexing cost is charged: this measures the best these bounds could possibly do."""
import sys, os, random, math, statistics as st
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H, os.path.join(H, '../phase123'), os.path.join(H, '../phase122/repro121')]
from mbr import MBR, BnB, INF
from gen_hard import Inst
from benchmark_portable import change
from scipy.optimize import linprog
class Logged(MBR):
    def solve(self, b, t, ub):
        e0 = self.expanded; v = super().solve(b, t, ub)
        if self.logging and self.expanded > e0: self.seen.append((b, t))
        return v
res = dict(expanded=0, any_subset=0, n_subsets=[], R=[], G=[], LP=[], frac_gt_G=0, ceil_ok=0)
for n, m, seeds in ((20, 28, range(4)), (24, 36, range(2))):
    for seed in seeds:
        p = Inst(n, m, 132000 + seed, deadline=10); r = random.Random(seed + 7)
        M = Logged.__new__(Logged); M.logging = False; M.seen = []; MBR.__init__(M, p)
        for step in range(24):
            kind = r.choice(['outcome'] * 3 + ['wait', 'viability']); s, w = change(p, r, kind)
            M.seen = []; M.logging = True; M.update(kind, s, w); M.logging = False
            c = M.c; dmax = max(c.delay)
            entries = [(S, t2, v) for (S, t2), (v, _) in M.E.items() if v != INF and v > 0]
            for (B, t) in set(M.seen):
                if c.terminal(B): continue
                e = M.E.get((B, t)); tv = e[0] if e else None
                if tv is None or tv == INF: continue
                adm = [c.cost[x] for x in range(c.m) if t + c.delay[x] <= c.D and not (B & ~c.safe[x]) and (B & c.pos[x]) and (B & ~c.pos[x])]
                c0 = min(adm); nb = B.bit_count(); h = c.h(B, t)
                res['expanded'] += 1
                fam = {}
                for S, t2, v in entries:
                    if S & B == S and S != B and (t2 <= t or t2 + (S.bit_count() - 1) * dmax <= c.D):
                        a = S.bit_count() * v - S.bit_count() * c0
                        if a > 0 and a > fam.get(S, 0): fam[S] = a
                res['n_subsets'].append(len(fam))
                if not fam:
                    for k in ('R', 'G', 'LP'): res[k].append(0.0)
                    continue
                res['any_subset'] += 1
                gap = tv - h
                def closed(bound_total):
                    bv = bound_total / nb
                    return 0.0 if gap <= 1e-12 else max(0.0, min(1.0, (bv - h) / gap))
                single = nb * c0 + max(fam.values())
                used = 0; g = nb * c0
                for S, a in sorted(fam.items(), key=lambda z: -z[1]):
                    if not (S & used): used |= S; g += a
                Sl = list(fam); al = [fam[S] for S in Sl]; Bl = [x for x in range(n) if B >> x & 1]
                if len(Sl) > 1:
                    A = [[1.0 if (S >> x & 1) else 0.0 for S in Sl] for x in Bl]
                    lp = -linprog([-a for a in al], A_ub=A, b_ub=[1.0] * len(Bl), bounds=[(0, None)] * len(al), method='highs').fun
                else: lp = al[0]
                frac = nb * c0 + lp
                assert frac <= nb * tv + 1e-6 and g <= frac + 1e-6
                z = sum(max((fam[S] / S.bit_count() for S in Sl if S >> x & 1), default=0) for x in Bl)
                res['ceil_ok'] += z >= lp - 1e-6
                res['frac_gt_G'] += frac > g + 1e-9
                res['R'].append(closed(single)); res['G'].append(closed(g)); res['LP'].append(closed(frac))
E = res['expanded']
print('expanded states analysed', E, '| with >=1 usable cached subset %d (%.1f%%)' % (res['any_subset'], 100 * res['any_subset'] / E),
      '| usable subsets per state: median', st.median(res['n_subsets']), 'max', max(res['n_subsets']))
for k in ('R', 'G', 'LP'):
    x = res[k]; print(f'{k:3s}: share of heuristic-to-optimum gap closed: median {st.median(x):.3f} mean {st.mean(x):.3f}; states with >=50% closed: {sum(1 for v in x if v >= .5)}')
print('LP strictly above greedy disjoint in', res['frac_gt_G'], 'states; dual ceiling valid in', res['ceil_ok'])
