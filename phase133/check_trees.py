"""Re-derive the paper's published fault trees from the dependency encoding and evaluate them."""
from fractions import Fraction as F
from stamp_case import ELEMENTS, UP, TIME, COST
def split(B, t): return [e for e in B if e in UP[t]], [e for e in B if e not in UP[t]]
# trees: (test, bad_subtree, good_subtree); leaves are outcome labels
FIG7 = ('T6', ('T2', ('T1', 'INPUT', 'C1'), ('T5', 'C3**', 'C6')),
              ('T4', ('T3', 'C2', 'C4'), ('T8', 'C5*', 'RTOK')))
FIG12 = ('T7', ('T1', 'INPUT', ('T2', 'C1', 'C3**')),
               ('T4', ('T3', 'C2', 'C4'), ('T6', 'C6', ('T8', 'C5*', 'RTOK'))))
FIG13 = ('T7', ('T1', 'INPUT', ('T2', 'C1', 'C3**')),
               ('T6', 'C6', ('T8', ('T4', ('T3', 'C2', 'C4'), 'C5*'), 'RTOK')))
LEAF = {'INPUT': {'IN'}, 'C1': {'C1'}, 'C2': {'C2'}, 'C4': {'C4'}, 'C6': {'C6'}, 'RTOK': {'RTOK'},
        'C3**': {'C3', 'C7', 'C9'}, 'C5*': {'C5', 'C8'}}
def walk(tree, B, acc_c, acc_t, out):
    if isinstance(tree, str):
        assert set(B) == LEAF[tree], (tree, B); out.append((B, acc_c, acc_t)); return
    t, bad, good = tree; Bb, Bg = split(B, t)
    assert Bb and Bg, ('non-splitting', t, B)
    walk(bad, Bb, acc_c + COST[t], acc_t + TIME[t], out); walk(good, Bg, acc_c + COST[t], acc_t + TIME[t], out)
for name, tr in (('Fig 7 (unweighted)', FIG7), ('Fig 12 (cost)', FIG12), ('Fig 13 (time)', FIG13)):
    out = []; walk(tr, ELEMENTS, 0, 0, out)
    n = len(ELEMENTS)
    ec = sum(F(len(B)) * c for B, c, _ in out) / n; et = sum(F(len(B)) * t for B, _, t in out) / n
    nt8 = sum(1 for _ in out)
    print(f'{name}: consistent with encoding; E[cost|11 equiprobable elements]={float(ec):.2f}  E[time]={float(et):.2f}  worst-case time={max(t for _,_,t in out)}  worst-case cost={max(c for _,c,_ in out)}')
# reproduce the paper's printed 'average number of tests' (averaged over the 8 isolated outcomes)
print('paper-printed averages: Fig7 3.0, Fig12 3.125, Fig13 3.375')
for name, tr in (('Fig 7', FIG7), ('Fig 12', FIG12), ('Fig 13', FIG13)):
    out = []; walk(tr, ELEMENTS, 0, 0, out)
    depth = []
    def d(tree, k):
        if isinstance(tree, str): depth.append(k); return
        d(tree[1], k + 1); d(tree[2], k + 1)
    d(tr, 0)
    print(name, 'recomputed average over 8 outcomes =', sum(depth) / len(depth), 'max', max(depth), 'min', min(depth))
