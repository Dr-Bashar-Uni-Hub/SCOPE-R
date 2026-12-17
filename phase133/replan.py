"""Replanning on the STAMP case with source-motivated update events.
Events (each applied as single-element updates in sequence):
  unavailable(s): test equipment / test point not available (source: 'untestable test points')
                  -> waiting-safety of s removed for every element (n tightening updates)
  restore(s):     the reverse (n loosening updates)
  cost(s):        learning revision of the test cost by -20%..+25% (source: 'learning ... updating of
                  test times and test costs'); magnitudes are our assumption
  time(s):        learning revision of the test time to its Table 7 value +-5 (one slot)
  Costs are redrawn around the Table 7 value; at most one test is unavailable at a time.
  The redesign scenario (source, paper 2) deletes T5 and then T2.
Every value is checked against the exhaustive DP."""
import sys, os, math, random, csv
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, '../phase123')]
from mbr import exhaustive, BnB, MBR
from stamp_case import build
def same(a, b): return a == b or (math.isfinite(a) and math.isfinite(b) and abs(a - b) <= 1e-9 * max(1, abs(b)))
def apply(p, solvers, kind, s, w):
    if kind == 'cost' or kind == 'delay': pass
    for x in solvers.values(): x.update(kind, s, w)
def event(p, r, solvers, unavailable, base):
    s = r.randrange(p.m)
    if unavailable and s in unavailable: k = 'restore'
    elif unavailable: k = r.choice(['restore', 'cost', 'time']); s = next(iter(unavailable)) if k == 'restore' else s
    else: k = r.choice(['unavail', 'cost', 'time'])
    ex0 = {k2: v.expanded for k2, v in solvers.items()}; n_up = 0
    if k in ('unavail', 'restore'):
        val = (k == 'restore')
        for w in range(p.n):
            if p.wait[s][w] != val:
                p.wait[s][w] = val; apply(p, solvers, 'wait', s, w); n_up += 1
        (unavailable.discard if val else unavailable.add)(s)
    elif k == 'cost':
        p.cost[s] = round(base.cost[s] * r.uniform(0.8, 1.25), 2); apply(p, solvers, 'cost', s, 0); n_up = 1
    else:
        d = base.delay[s] + r.choice([-1, 1])
        if d < 1: d = base.delay[s] + 1
        p.delay[s] = d; apply(p, solvers, 'delay', s, 0); n_up = 1
    ve = exhaustive(p)[0]
    for nm, x in solvers.items(): assert same(x.value, ve), (nm, k, x.value, ve)
    return k, n_up, {k2: solvers[k2].expanded - ex0[k2] for k2 in solvers}, ve
rows = []
for D in (70, 80):
    for seed in range(20):
        p = build(objective='cost', deadline=D); r = random.Random(133000 + seed + D)
        S = {'mbr': MBR(p), 'bnb': BnB(p)}; un = set(); base = build(objective='cost', deadline=D)
        for step in range(30):
            k, nu, ex, v = event(p, r, S, un, base)
            rows.append(dict(D=D, seed=seed, step=step, event=k, single_updates=nu, value=v,
                             mbr_exp=ex['mbr'], bnb_exp=ex['bnb']))
# redesign scenario
p = build(objective='cost'); S = {'mbr': MBR(p), 'bnb': BnB(p)}
red = []
for t in (4, 1):   # T5 then T2 (0-based indices)
    ex0 = {k: v.expanded for k, v in S.items()}
    for w in range(p.n):
        p.wait[t][w] = False
        for x in S.values(): x.update('wait', t, w)
    ve = exhaustive(p)[0]; assert all(same(x.value, ve) for x in S.values())
    red.append((p.names[t], ve, S['mbr'].expanded - ex0['mbr'], S['bnb'].expanded - ex0['bnb']))
os.makedirs(os.path.join(H, 'results'), exist_ok=True)
with open(os.path.join(H, 'results', 'stamp_replan.csv'), 'w', newline='') as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
import statistics as st
print('events', len(rows), 'single-element updates', sum(r_['single_updates'] for r_ in rows), 'all exact vs exhaustive DP')
for k in ('unavail', 'restore', 'cost', 'time'):
    R = [x for x in rows if x['event'] == k]
    if not R: continue
    z = sum(1 for x in R if x['mbr_exp'] == 0)
    print(f"{k:8s} n={len(R):3d}  MBR zero-search {z:3d} ({100*z/len(R):.0f}%)  expansions MBR {sum(x['mbr_exp'] for x in R):5d} BnB {sum(x['bnb_exp'] for x in R):5d}")
inf = sum(1 for x in rows if x['value'] == math.inf); print('events with infeasible result', inf)
print('redesign (delete test):', red)
