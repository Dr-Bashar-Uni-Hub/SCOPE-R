import sys, os, random, time, gc, math, csv
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H, os.path.join(H, '../phase123'), os.path.join(H, '../phase122/repro121')]
from mbr import MBR, exhaustive
from mbr_g import MBRG
from gen_hard import Inst
from benchmark_portable import change
rows = []
for n, m, seeds in [tuple(int(x) for x in a.split("/")[:2]) + (range(int(a.split("/")[2])),) for a in sys.argv[1:]] or ((20, 28, range(4)), (24, 36, range(3))):
    for seed in seeds:
        p = Inst(n, m, 132000 + seed, deadline=10); r = random.Random(seed + 7)
        S = {'mbr': MBR(p), 'g': MBRG(p)}
        for step in range(24):
            kind = r.choice(['outcome'] * 3 + ['wait', 'viability']); s, w = change(p, r, kind)
            el = {}; ex = {}
            for k in (['mbr', 'g'] if step % 2 else ['g', 'mbr']):
                e0 = S[k].expanded; gc.collect(); gc.disable(); t0 = time.perf_counter()
                S[k].update(kind, s, w); el[k] = time.perf_counter() - t0; gc.enable(); ex[k] = S[k].expanded - e0
            a, b = S['mbr'].value, S['g'].value
            assert a == b or abs(a - b) <= 1e-7 * max(1, abs(a)), (n, seed, step, a, b)
            rows.append(dict(n=n, seed=seed, step=step, kind=kind, mbr_exp=ex['mbr'], g_exp=ex['g'], mbr_s=el['mbr'], g_s=el['g']))
os.makedirs(os.path.join(H, 'results'), exist_ok=True)
with open(os.path.join(H, 'results', 'probe_g_' + '_'.join(a.replace('/', '-') for a in sys.argv[1:]) + '.csv' if sys.argv[1:] else 'probe_g.csv'), 'w', newline='') as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
for n in sorted({x["n"] for x in rows}):
    R = [x for x in rows if x['n'] == n]
    me, ge = sum(x['mbr_exp'] for x in R), sum(x['g_exp'] for x in R)
    mt, gt = sum(x['mbr_s'] for x in R), sum(x['g_s'] for x in R)
    print(f'n={n}: expansions MBR {me} MBR-G {ge} ({100*(me-ge)/me:.1f}% fewer) | time MBR {mt:.2f}s MBR-G {gt:.2f}s (MBR-G/MBR = {gt/mt:.2f})')
