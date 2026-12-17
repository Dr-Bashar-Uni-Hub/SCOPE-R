"""Exactness of MBRPack (natural residual packing) against exhaustive DP, frozen fresh solver and exact-rational oracle.
Streams mix all five update kinds; an outcome-heavy mode stresses the new bound."""
import sys, os, random, math, time
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H, os.path.join(H, '../phase132'), os.path.join(H, '../phase123'), os.path.join(H, '../phase122/fuzz'),
                os.path.join(H, '../phase122/repro121/baseline/phase115')]
from mbr import exhaustive, MBR
from mbr_pack import MBRPack, MBRPackH
from verified import fresh
import oracle
from gen_small import gen  # same generator family as phase123/test_exact.py
def mutate(p, r, kind):
    s = r.randrange(p.m); w = r.randrange(p.n)
    if kind == 'cost': p.cost[s] = float(r.choice([0, 1, 2, 3, 5, 8, 13, 21]))
    elif kind == 'delay': p.delay[s] = r.randint(1, 5)
    elif kind == 'outcome': p.outcomes[s][w] ^= 1
    elif kind == 'wait': p.wait[s][w] = not p.wait[s][w]
    else: p.actions[w] = r.randrange(1, 16) if r.random() < .3 else 1 << r.randrange(4)
    return s, w
def eq(a, b): return a == b or (math.isfinite(a) and math.isfinite(b) and abs(a - b) <= 1e-7 * max(1, abs(b)))
def ov(p):
    v = oracle.solve(p.n, p.m, tuple(p.actions), tuple(map(tuple, p.outcomes)), tuple(p.delay),
                     tuple(map(tuple, p.wait)), tuple(int(c) for c in p.cost), p.deadline)
    return math.inf if v is None else float(v)
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 132101
N = int(sys.argv[2]) if len(sys.argv) > 2 else 300
mode = sys.argv[3] if len(sys.argv) > 3 else 'mixed'
r = random.Random(seed)
checks = fin = ora = trans = 0; t0 = time.time(); hits = 0
KINDS = ['cost', 'delay', 'outcome', 'wait', 'viability']
for inst in range(N):
    n = r.randint(4, 11); m = r.randint(3, 12); p = gen(r, n, m)
    S = {'pack': MBRPack(p), 'packH': MBRPackH(p),
         'pack_noT_noUB': MBRPack(p, temporal=False, use_ub=False)}
    v0 = exhaustive(p)[0]
    for k, x in S.items(): assert eq(x.value, v0), (inst, 'init', k, x.value, v0)
    prev = v0
    for step in range(40):
        kind = r.choice(['outcome'] * 3 + ['wait', 'viability']) if mode == 'outcome' else r.choice(KINDS)
        s, w = mutate(p, r, kind)
        for x in S.values(): x.update(kind, s, w)
        ve = exhaustive(p)[0]; vf = fresh(p)[0]; checks += 1; fin += math.isfinite(ve)
        trans += math.isfinite(ve) != math.isfinite(prev); prev = ve
        if not eq(ve, vf): raise SystemExit(('ORACLE DISAGREE', inst, step, ve, vf))
        if n <= 8 and step % 4 == 0:
            o = ov(p); ora += 1; assert eq(o, ve), ('rational', inst, step, o, ve)
        for k, x in S.items():
            if not eq(x.value, ve): raise SystemExit(('MISMATCH', k, inst, step, kind, s, w, x.value, ve))
    hits += S['pack'].pstats['with_family']
print('mode', mode, 'seed', seed, 'instances', N, 'updates', checks, 'finite', fin, 'feasibility transitions', trans,
      'rational checks', ora, 'entries with a natural family (pack)', hits, 'secs', round(time.time() - t0, 1), 'ALL EXACT')
