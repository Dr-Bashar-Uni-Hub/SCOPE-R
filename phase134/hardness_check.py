"""Computational check of the feasible-to-feasible, unit-cost reoptimization chain (FPR item 1).

Instance family: n hypotheses with pairwise distinct terminal actions (identification), unit test
costs, unit delays, no deadline pressure, no safety restrictions, uniform prior.
Chain: [0|Q] -> restore Y entry by entry -> [Y|Q] -> remove Q entries -> [Y|0].
Checks at every step: feasibility (exhaustive DP finite); start value (n-1)(n+2)/(2n);
final value equals the value of the original instance Y; number of single-entry changes
= nnz(Y) + (n-1) <= nm + n - 1.
"""
import sys, os, random, math
from fractions import Fraction as Fr
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, '../phase123')]
from mbr import exhaustive
class P: pass
def model(n, cols):
    p = P(); p.n = n; p.m = len(cols); p.deadline = n   # depth <= n-1 with unit delays: deadline never binds
    p.outcomes = [list(c) for c in cols]; p.delay = [1] * p.m
    p.wait = [[True] * n for _ in cols]; p.cost = [1.0] * p.m
    p.actions = [1 << w for w in range(n)]
    return p
def separating(n, Y):
    sig = {tuple(c[w] for c in Y) for w in range(n)}
    return len(sig) == n
r = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 134001)
N = int(sys.argv[2]) if len(sys.argv) > 2 else 200
steps_total = 0; worst_ratio = 0
for it in range(N):
    n = r.randint(2, 8); m = r.randint(max(1, (n - 1).bit_length()), 7)   # m >= ceil(log2 n): separation possible
    while True:
        Y = [[r.randrange(2) for _ in range(n)] for _ in range(m)]
        if separating(n, Y): break
    vY = exhaustive(model(n, Y))[0]; assert math.isfinite(vY)
    Q = [[1 if w == i else 0 for w in range(n)] for i in range(n - 1)]
    cur = [[0] * n for _ in range(m)] + [row[:] for row in Q]
    v0 = exhaustive(model(n, cur))[0]
    assert abs(v0 - (n - 1) * (n + 2) / (2 * n)) < 1e-12, ('start', n, v0)
    steps = 0
    for s in range(m):
        for w in range(n):
            if Y[s][w]:
                cur[s][w] = 1; steps += 1
                v = exhaustive(model(n, cur))[0]; assert math.isfinite(v), ('infeasible during restore', it)
    for i in range(n - 1):
        cur[m + i][i] = 0; steps += 1
        v = exhaustive(model(n, cur))[0]; assert math.isfinite(v), ('infeasible during removal', it)
    assert abs(v - vY) < 1e-12, ('final != original', it, v, vY)
    assert steps <= n * m + n - 1
    steps_total += steps
print('instances', N, 'single-entry steps', steps_total, 'every intermediate feasible; start value (n-1)(n+2)/(2n) confirmed; final value = original optimum: PASS')
