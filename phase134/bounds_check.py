"""Exhaustive verification of the residual-cost theorem, cost-gap decomposition, fractional packing
(and its LP dual), dual ceiling, and necessity of the time condition (FPR items 2, 3, 5).

F(B,t) = |B| V(B,t). For nonterminal (B,t) with finite value, c0 = min cost of a test admissible and
splitting at (B,t). Cached subsets S_i (proper, nonempty) carry L_i <= F(S_i, t_i) with t_i <= t.
"""
import sys, os, random, math, itertools
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, '../phase132'), os.path.join(H, '../phase123')]
from mbr import Compiled, INF
from gen_small import gen
from scipy.optimize import linprog
def solve_all(p):
    c = Compiled(p); memo = {}
    def V(b, t):
        k = (b, t)
        if k in memo: return memo[k][0]
        if c.terminal(b): memo[k] = (0.0, -1); return 0.0
        best, bs = INF, -1; nb = b.bit_count()
        for s in range(c.m):
            t2 = t + c.delay[s]
            if t2 > c.D or b & ~c.safe[s]: continue
            x = b & c.pos[s]; y = b ^ x
            if not x or not y: continue
            q = c.cost[s] + (x.bit_count() * V(x, t2) + y.bit_count() * V(y, t2)) / nb
            if q < best: best, bs = q, s
        memo[k] = (best, bs); return best
    return V, memo, c
def path_costs(c, memo, b, t, V):
    """cost of each hypothesis under the optimal policy from (b,t)."""
    out = {}
    def go(B, T, acc):
        if c.terminal(B):
            for w in range(c.n):
                if B >> w & 1: out[w] = acc
            return
        V(B, T); s = memo[(B, T)][1]; x = B & c.pos[s]
        go(x, T + c.delay[s], acc + c.cost[s]); go(B ^ x, T + c.delay[s], acc + c.cost[s])
    go(b, t, 0.0); return out
def restricted_costs(c, memo, b, t, S, V):
    """cost of each w in S under the restriction of the optimal policy for b to S (skip non-splitting)."""
    out = {}
    def go(B, T, Sp, acc):
        if c.terminal(B) or c.terminal(Sp):
            for w in range(c.n):
                if Sp >> w & 1: out[w] = acc
            return
        V(B, T); s = memo[(B, T)][1]; x = B & c.pos[s]; t2 = T + c.delay[s]
        sx, sy = Sp & x, Sp & ~x
        if sx and sy:
            go(x, t2, sx, acc + c.cost[s]); go(B ^ x, t2, sy, acc + c.cost[s])
        else:
            go(x if sx else B ^ x, t2, Sp, acc)
    go(b, t, S, 0.0); return out
def lp_pack(B_list, subsets, a):
    # max sum l_i a_i  s.t. for each w: sum_{i: w in S_i} l_i <= 1, l >= 0
    if not subsets: return 0.0
    A = [[1.0 if (S >> w & 1) else 0.0 for S in subsets] for w in B_list]
    res = linprog([-x for x in a], A_ub=A, b_ub=[1.0] * len(B_list), bounds=[(0, None)] * len(a), method='highs')
    assert res.status == 0; return -res.fun
def lp_dual(B_list, subsets, a):
    # min sum z_w s.t. sum_{w in S_i} z_w >= a_i, z >= 0
    if not subsets: return 0.0
    A = [[-1.0 if (S >> w & 1) else 0.0 for w in B_list] for S in subsets]
    res = linprog([1.0] * len(B_list), A_ub=A, b_ub=[-x for x in a], bounds=[(0, None)] * len(B_list), method='highs')
    assert res.status == 0; return res.fun
r = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 134101)
N = int(sys.argv[2]) if len(sys.argv) > 2 else 150
TOL = 1e-7
cnt = dict(states=0, residual=0, decomp=0, packs=0, strict_frac=0, ceil=0, ceil_strict=0, time_violations=0, inf_prop=0, zero_c0=0)
for it in range(N):
    n = r.randint(3, 8); m = r.randint(2, 9); p = gen(r, n, m)
    if r.random() < 0.3:
        for s in range(m):
            if r.random() < 0.3: p.cost[s] = 0.0
    V, memo, c = solve_all(p)
    full = (1 << n) - 1
    for B in range(1, full + 1):
        if B.bit_count() < 2: continue
        for t in range(c.D + 1):
            vB = V(B, t)
            if c.terminal(B) or vB == INF: continue
            adm = [c.cost[s] for s in range(c.m) if t + c.delay[s] <= c.D and not (B & ~c.safe[s])
                   and (B & c.pos[s]) and (B & ~c.pos[s])]
            c0 = min(adm); cnt['zero_c0'] += c0 == 0
            FB = B.bit_count() * vB; cnt['states'] += 1
            subs = [S for S in range(1, B) if S & B == S and S != B]
            # residual theorem for every subset, with exact F(S,t') at every t' <= t
            for S in subs:
                for tp in range(t + 1):
                    vS = V(S, tp)
                    if vS == INF: raise SystemExit(('inf subset of finite B', it, B, S))
                    L = S.bit_count() * vS
                    assert FB >= L + (B.bit_count() - S.bit_count()) * c0 - TOL, ('RESIDUAL', it, B, S, t, tp)
                    cnt['residual'] += 1
                # necessity of t' <= t: a later cached value need not be a valid input
                for tp in range(t + 1, c.D + 1):
                    vS = V(S, tp)
                    if vS != INF and FB < S.bit_count() * vS + (B.bit_count() - S.bit_count()) * c0 - TOL:
                        cnt['time_violations'] += 1
            # exact cost-gap decomposition for a random subset
            S = r.choice(subs)
            pc = path_costs(c, memo, B, t, V); rc = restricted_costs(c, memo, B, t, S, V)
            excl = sum(pc[w] for w in range(n) if (B >> w & 1) and not (S >> w & 1))
            removed = sum(pc[w] - rc[w] for w in rc)
            subopt = sum(rc.values()) - S.bit_count() * V(S, t)
            assert abs(FB - S.bit_count() * V(S, t) - (excl + removed + subopt)) < 1e-6
            assert excl >= -TOL and removed >= -TOL and subopt >= -TOL; cnt['decomp'] += 1
            # fractional packing with random cached families (valid lower bounds, earlier times)
            k = min(len(subs), r.randint(1, 6)); fam = r.sample(subs, k)
            L = [S.bit_count() * V(S, r.randint(0, t)) * r.choice([1.0, 1.0, r.random()]) for S in fam]
            a = [max(0.0, Li - S.bit_count() * c0) for Li, S in zip(L, fam)]
            Bl = [w for w in range(n) if B >> w & 1]
            lp = lp_pack(Bl, fam, a); du = lp_dual(Bl, fam, a)
            assert abs(lp - du) < 1e-6, ('duality', lp, du)
            Hb = B.bit_count() * c0 + lp
            assert FB >= Hb - 1e-6, ('PACKING', it, B, t, FB, Hb)
            cnt['packs'] += 1
            best_single = max(a) if a else 0.0
            cnt['strict_frac'] += lp > best_single + 1e-9
            z = sum(max((ai / S.bit_count() for ai, S in zip(a, fam) if S >> w & 1), default=0.0) for w in Bl)
            assert z >= lp - 1e-6 and z <= sum(a) + 1e-9, ('CEILING', z, lp, sum(a)); cnt['ceil'] += 1
            cnt['ceil_strict'] += z < sum(a) - 1e-9
print(cnt, 'ALL CHECKS PASS')
