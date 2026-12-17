"""Effect of natural residual packing on world-local update streams (same streams as phase132 probe).
Records per update: expansions and time for MBR, MBRPack, MBRH, MBRPackH; bound diagnostics."""
import sys, os, random, time, gc, csv, math
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H, os.path.join(H, '../phase123'), os.path.join(H, '../phase122/repro121')]
from mbr import MBR, MBRH, BnB
from mbr_pack import MBRPack, MBRPackH
from gen_hard import Inst
from benchmark_portable import change
rows = []; diag = dict(bounded=0, fam=0, strength_num=0.0, raised=0, true_checked=0, gap_closed=[])
for n, m, seeds in ((20, 28, range(4)), (24, 36, range(3))):
    for seed in seeds:
        p = Inst(n, m, 132000 + seed, deadline=10); r = random.Random(seed + 7)
        S = {'mbr': MBR(p), 'pack': MBRPack(p), 'mbrH': MBRH(p), 'packH': MBRPackH(p)}
        for step in range(24):
            kind = r.choice(['outcome'] * 3 + ['wait', 'viability']); s, w = change(p, r, kind)
            el = {}; ex = {}
            order = list(S); r2 = random.Random(step); r2.shuffle(order)
            for k in order:
                e0 = S[k].expanded; gc.collect(); gc.disable(); t0 = time.perf_counter()
                S[k].update(kind, s, w); el[k] = time.perf_counter() - t0; gc.enable(); ex[k] = S[k].expanded - e0
            vals = {round(x.value, 9) if math.isfinite(x.value) else x.value for x in S.values()}
            assert len(vals) == 1, (n, seed, step, {k: x.value for k, x in S.items()})
            # bound strength on the bounded states: compare with heuristic and with the true new value
            pk = S['pack']; c = pk.c
            for (B, t), bv in list(pk.extraL.items())[:40]:
                h = c.h(B, t); diag['bounded'] += 1
                if bv > h + 1e-12: diag['raised'] += 1
                fresh = BnB.__new__(BnB); fresh.p = p; fresh.temporal = True; fresh.E = {}; fresh.L = {}; fresh.Et = {}
                fresh.expanded = 0; fresh.compile(); tv = fresh.solve(B, t, INF := math.inf)
                if math.isfinite(tv) and tv > h + 1e-12:
                    diag['gap_closed'].append(min(1.0, max(0.0, (bv - h) / (tv - h))) if math.isfinite(bv) else 1.0)
            rows.append(dict(n=n, seed=seed, step=step, kind=kind, **{k + '_exp': ex[k] for k in S}, **{k + '_s': el[k] for k in S}))
os.makedirs(os.path.join(H, 'results'), exist_ok=True)
with open(os.path.join(H, 'results', 'probe_pack.csv'), 'w', newline='') as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
import statistics as st
for n in (20, 24):
    R = [x for x in rows if x['n'] == n]
    tot = {k: sum(x[k + '_exp'] for x in R) for k in ('mbr', 'pack', 'mbrH', 'packH')}
    tim = {k: sum(x[k + '_s'] for x in R) for k in ('mbr', 'pack', 'mbrH', 'packH')}
    print(f'n={n}: expansions', tot, ' time MBR/Pack %.2f  MBRH/PackH %.2f' % (tim['mbr'] / tim['pack'], tim['mbrH'] / tim['packH']))
g = diag['gap_closed']
print('bounded states sampled', diag['bounded'], 'raised above heuristic', diag['raised'],
      'gap closed between heuristic and true value: median %.2f mean %.2f (n=%d)' % (st.median(g), st.mean(g), len(g)) if g else '')
