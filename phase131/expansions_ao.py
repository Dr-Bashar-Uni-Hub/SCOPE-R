"""Deterministic node-expansion totals for MBR, fresh BnB and fresh AO* on the identical update streams
(same instance seeds and stream generators as bench.py / bench_heart.py)."""
import sys, os, random, csv
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H, os.path.join(H, '../phase123'), os.path.join(H, '../phase124'), os.path.join(H, '../phase122/repro121')]
from aostar import AOStar, IncAOStar
from mbr import MBR, BnB
from gen_hard import Inst
from benchmark_portable import change
rows = []
def run(p, events):
    A = {'mbr': MBR(p), 'bnb': BnB(p), 'aostar': AOStar(p), 'iaostar': IncAOStar(p)}; e0 = {k: o.expanded for k, o in A.items()}
    for ev in events(p):
        for o in A.values(): o.update(*ev)
    return {k: A[k].expanded - e0[k] for k in A}
which = sys.argv[1]
if which == 'syn':
    for tag, n, m, seeds in [('12/16', 12, 16, 6), ('16/24', 16, 24, 6), ('20/28', 20, 28, 5), ('24/36', 24, 36, 4)]:
        tot = {'mbr': 0, 'bnb': 0, 'aostar': 0, 'iaostar': 0}
        for regime in ('balanced', 'cost_dominated'):
            for seed in range(seeds):
                base = 123000 + n * 100 + seed + (regime == 'balanced') * 50000
                def events(p, base=base, regime=regime):
                    r = random.Random(base + 7)
                    for _ in range(24):
                        kind = r.choice(['cost'] * 7 + ['delay', 'outcome', 'wait', 'viability']) if regime == 'cost_dominated' else r.choice(['cost', 'delay', 'outcome', 'wait', 'viability'])
                        s, w = change(p, r, kind); yield (kind, s, w)
                e = run(Inst(n, m, base, deadline=10), events)
                for k in tot: tot[k] += e[k]
        rows.append(dict(setting=tag, **tot)); print(tag, tot, flush=True)
else:
    sys.argv = ['x', '12', '1', '1']
    import heart, bench_heart as bh
    rws, _ = heart.consistent(heart.load(), 'overlap')
    for D, streams, label in [(12, 7, 'Real 6 h'), (16, 8, 'Real 8 h')]:
        tot = {'mbr': 0, 'bnb': 0, 'aostar': 0, 'iaostar': 0}
        for stv in range(streams):
            def events(p, D=D, stv=stv):
                r = random.Random(124000 + D * 100 + stv)
                for _ in range(30): yield bh.event(p, r)
            e = run(heart.HeartInstance(rws, D, 'overlap', safe_num=99), events)
            for k in tot: tot[k] += e[k]
        rows.append(dict(setting=label, **tot)); print(label, tot, flush=True)
fn = os.path.join(H, 'results', f'aostar_expansions_{which}.csv')
with open(fn, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
