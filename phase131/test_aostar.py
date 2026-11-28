"""Exactness of best-first AO* (cmin and Huffman heuristics) vs independent exhaustive DP and the
exact-rational oracle, over random models incl. infeasible ones, overlapping action sets, deadlines,
safety, and sequential updates (fresh re-solve)."""
import sys, os, random, math
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H, os.path.join(H, '../phase123'), os.path.join(H, '../phase122/fuzz')]
from aostar import AOStar
from mbr import exhaustive, INF
import oracle
class P: pass
def gen(r):
    p = P(); n = r.randint(3, 10); m = r.randint(2, 10); p.n, p.m = n, m; p.deadline = r.randint(2, 10)
    p.actions = [(1 << r.randrange(4)) | ((1 << r.randrange(4)) if r.random() < .4 else 0) for _ in range(n)]
    p.outcomes = [[r.randrange(2) for _ in range(n)] for _ in range(m)]
    p.delay = [r.choice([1, 1, 2, 3, 4]) for _ in range(m)]
    p.wait = [[r.random() > .08 for _ in range(n)] for _ in range(m)]
    p.cost = [float(r.choice([0, 1, 2, 3, 5, 8, 13])) for _ in range(m)]
    return p
def mutate(p, r):
    k = r.choice(['cost', 'delay', 'outcome', 'wait', 'viability']); s = r.randrange(p.m); w = r.randrange(p.n)
    if k == 'cost': p.cost[s] = float(r.choice([0, 1, 2, 3, 5, 8, 13]))
    elif k == 'delay': p.delay[s] = r.randint(1, 5)
    elif k == 'outcome': p.outcomes[s][w] ^= 1
    elif k == 'wait': p.wait[s][w] = not p.wait[s][w]
    else: p.actions[w] = r.randrange(1, 16)
    return k, s, w
same = lambda a, b: a == b or (math.isfinite(a) and math.isfinite(b) and abs(a - b) <= 1e-7 * max(1, abs(b)))
r = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 131001); N = int(sys.argv[2]) if len(sys.argv) > 2 else 300
checks = fin = rat = 0
for inst in range(N):
    p = gen(r); A = AOStar(p); AH = AOStar(p, huffman=True)
    for step in range(25):
        if step: k, s, w = mutate(p, r); A.update(k, s, w); AH.update(k, s, w)
        v = exhaustive(p)[0]; checks += 1; fin += math.isfinite(v)
        if not (same(A.value, v) and same(AH.value, v)):
            print('MISMATCH', inst, step, A.value, AH.value, v); sys.exit(1)
        if p.n <= 7 and step % 5 == 0:
            o = oracle.solve(p.n, p.m, tuple(p.actions), tuple(map(tuple, p.outcomes)), tuple(p.delay), tuple(map(tuple, p.wait)), tuple(int(c) for c in p.cost), p.deadline)
            assert same(INF if o is None else float(o), v); rat += 1
print(f'AO* exact on {checks} models ({fin} feasible, {checks-fin} infeasible), both heuristics; exact-rational checks {rat}')
