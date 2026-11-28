"""Exactness of incremental AO* (both heuristics) vs exhaustive DP and the exact-rational oracle over long random
update sequences: all five update kinds, both directions, failed/inapplicable reuse, feasible<->infeasible transitions."""
import sys, os, random, math, collections
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H, os.path.join(H, '../phase123'), os.path.join(H, '../phase122/fuzz')]
from aostar import IncAOStar
from mbr import exhaustive, INF
import oracle
class P: pass
def gen(r, mode):
    p = P(); n = r.randint(3, 10); m = r.randint(2, 10); p.n, p.m = n, m; p.deadline = r.randint(2, 10) if mode == 'mixed' else r.randint(7, 12)
    p.actions = [(1 << r.randrange(4)) | ((1 << r.randrange(4)) if r.random() < .4 else 0) for _ in range(n)]
    p.outcomes = [[r.randrange(2) for _ in range(n)] for _ in range(m)]
    p.delay = [r.choice([1, 1, 2, 3, 4]) for _ in range(m)]
    p.wait = [[r.random() > (.08 if mode == 'mixed' else .02) for _ in range(n)] for _ in range(m)]
    p.cost = [float(r.choice([0, 1, 2, 3, 5, 8, 13])) for _ in range(m)]
    return p
def mutate(p, r):
    k = r.choice(['cost', 'delay', 'outcome', 'wait', 'viability']); s = r.randrange(p.m); w = r.randrange(p.n)
    if k == 'cost': p.cost[s] = float(r.choice([0, 1, 2, 3, 5, 8, 13]))
    elif k == 'delay': p.delay[s] = r.randint(1, 5)
    elif k == 'outcome': p.outcomes[s][w] ^= 1
    elif k == 'wait': p.wait[s][w] = not p.wait[s][w]
    else:
        if bin(p.actions[w]).count('1') >= 2 and r.random() < .5:
            bits = [b for b in range(4) if p.actions[w] >> b & 1]; p.actions[w] &= ~(1 << r.choice(bits))
        else: p.actions[w] = r.randrange(1, 16)
    return k, s, w
same = lambda a, b: a == b or (math.isfinite(a) and math.isfinite(b) and abs(a - b) <= 1e-7 * max(1, abs(b)))
seed, N, mode = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else 'mixed'
r = random.Random(seed); cat = collections.Counter(); rat = 0
for inst in range(N):
    p = gen(r, mode); A = IncAOStar(p); AH = IncAOStar(p, huffman=True)
    for step in range(40):
        old = A.value; k, s, w = mutate(p, r); A.update(k, s, w); AH.update(k, s, w)
        v = exhaustive(p)[0]; cat['updates'] += 1; cat[k] += 1
        if math.isfinite(old) != math.isfinite(v): cat['feasibility transitions'] += 1
        if not (same(A.value, v) and same(AH.value, v)):
            print('MISMATCH', inst, step, k, A.value, AH.value, v); sys.exit(1)
        if p.n <= 7 and step % 6 == 0:
            o = oracle.solve(p.n, p.m, tuple(p.actions), tuple(map(tuple, p.outcomes)), tuple(p.delay), tuple(map(tuple, p.wait)), tuple(int(c) for c in p.cost), p.deadline)
            assert same(INF if o is None else float(o), v); rat += 1
print(f'incremental AO* exact ({mode}): {cat["updates"]} updates, {cat["feasibility transitions"]} feasibility transitions, exact-rational checks {rat};',
      {k: cat[k] for k in ['cost', 'delay', 'outcome', 'wait', 'viability']})
