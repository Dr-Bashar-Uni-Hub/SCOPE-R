"""Exhaustive check of subset monotonicity |S|V(S,t) <= |B|V(B,t) for all S subset B, all t."""
import sys, os, random, math, itertools
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H, os.path.join(H, '../phase123')]
from mbr import Compiled, INF
from gen_small import gen, P
def allV(p):
    c = Compiled(p); memo = {}
    def V(b, t):
        k = (b, t)
        if k in memo: return memo[k]
        if c.terminal(b): memo[k] = 0.0; return 0.0
        best = INF; nb = b.bit_count()
        for s in range(c.m):
            t2 = t + c.delay[s]
            if t2 > c.D or b & ~c.safe[s]: continue
            x = b & c.pos[s]; y = b ^ x
            if not x or not y: continue
            q = c.cost[s] + (x.bit_count() * V(x, t2) + y.bit_count() * V(y, t2)) / nb
            if q < best: best = q
        memo[k] = best; return best
    return V, c
r = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 132001)
N = int(sys.argv[2]) if len(sys.argv) > 2 else 400
pairs = tight = infprop = 0
for i in range(N):
    n = r.randint(3, 8); m = r.randint(2, 9); p = gen(r, n, m)
    V, c = allV(p)
    for B in range(1, 1 << n):
        for t in range(c.D + 1):
            vb = V(B, t)
            for w in range(n):
                if not (B >> w & 1) or B == 1 << w: continue
                S = B & ~(1 << w)
                vs = V(S, t)
                pairs += 1
                if vs == INF:
                    assert vb == INF, ('inf not propagated', i, B, S, t); infprop += 1; continue
                if vb == INF: continue
                lhs, rhs = S.bit_count() * vs, B.bit_count() * vb
                assert lhs <= rhs + 1e-9 * max(1, rhs), ('VIOLATION', i, B, S, t, vs, vb)
                tight += abs(lhs - rhs) <= 1e-9 * max(1, rhs)
print('models', N, 'state pairs', pairs, 'inf-propagations', infprop, 'tight (equality)', tight, 'NO VIOLATION')
