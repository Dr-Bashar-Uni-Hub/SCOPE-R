"""Exact optimal policies for the STAMP case with the SCOPE-R exhaustive DP and BnB."""
import sys, os, math
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, '../phase123')]
from mbr import exhaustive, BnB, Compiled
from stamp_case import build, ELEMENTS, TIME, COST, TESTS
def policy(p):
    b = BnB(p); c = b.c
    def rec(B, t):
        if c.terminal(B): return [e for i, e in enumerate(ELEMENTS) if B >> i & 1]
        v, s = b.E[(B, t)]; x = B & c.pos[s]
        return (p.names[s], rec(x, t + c.delay[s]), rec(B ^ x, t + c.delay[s]))
    return b.value, rec((1 << p.n) - 1, 0)
def stats(tree, n=11):
    out = []
    def w(tr, cc, tt):
        if isinstance(tr, list): out.append((len(tr), cc, tt)); return
        w(tr[1], cc + COST[tr[0]], tt + TIME[tr[0]]); w(tr[2], cc + COST[tr[0]], tt + TIME[tr[0]])
    w(tree, 0, 0)
    return (sum(k * c for k, c, _ in out) / n, sum(k * t for k, _, t in out) / n,
            max(t for _, _, t in out), max(c for _, c, _ in out))
if __name__ == '__main__':
    for obj in ('cost', 'time'):
        p = build(objective=obj); v, tr = policy(p); ve = exhaustive(p)[0]
        assert abs(v - ve) < 1e-9
        ec, et, wt, wc = stats(tr)
        print(f'exact {obj}-optimal: V={v:.2f}  E[cost]={ec:.2f} E[time]={et:.2f} worst time={wt} worst cost={wc}')
        print('   tree:', tr)
    print('price of deadline (cost objective, deadline on elapsed test time):')
    for D in range(30, 105, 5):
        p = build(objective='cost', deadline=D); v = exhaustive(p)[0]
        print(f'  D={D:3d}: ' + ('infeasible' if v == math.inf else f'{v:.2f}'))
