"""FPR item 4: q unaffected hypotheses + 1 updated, distinct actions, unit costs, all bipartitions.
Cache = all 3-element subsets of the unaffected hypotheses (constructed, not natural).
Compares single-subset, disjoint, fractional bounds with the exact value and the Huffman bound."""
import sys, os, math, itertools
from fractions import Fraction as Fr
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, '../phase123')]
from mbr import exhaustive
from scipy.optimize import linprog
class P: pass
def huff_total(k):   # optimal total depth for k equiprobable distinct leaves (binary)
    import heapq; h = [1] * k; heapq.heapify(h); L = 0
    while len(h) > 1: a = heapq.heappop(h); b = heapq.heappop(h); L += a + b; heapq.heappush(h, a + b)
    return L
print(' q | single | disjoint | fractional (LP) | 2q/3 formula | exact F(B) | Huffman bound')
for q in range(3, 10):
    n = q + 1
    # exact F(B) with all bipartitions as unit-cost tests
    p = P(); p.n = n
    tests = [[(mask >> w) & 1 for w in range(n)] for mask in range(1, 1 << (n - 1))]
    p.m = len(tests); p.outcomes = tests; p.delay = [1] * p.m; p.deadline = 2 * n
    p.wait = [[True] * n for _ in tests]; p.cost = [1.0] * p.m; p.actions = [1 << w for w in range(n)]
    F = n * exhaustive(p)[0]
    triples = list(itertools.combinations(range(q), 3)); a = 5 - 3  # F(triple)=5, c0=1
    single = n + a; disjoint = n + a * (q // 3)
    A = [[1.0 if w in T else 0.0 for T in triples] for w in range(q)]
    res = linprog([-a] * len(triples), A_ub=A, b_ub=[1.0] * q, bounds=[(0, None)] * len(triples), method='highs')
    frac = n - res.fun
    print(f'{q:2d} | {single:6d} | {disjoint:8d} | {frac:15.4f} | {float(n + Fr(2*q, 3)):12.4f} | {F:10.1f} | {huff_total(n):13d}')
    assert abs(frac - (n + 2 * q / 3)) < 1e-6 and abs(F - huff_total(n)) < 1e-9
    if q % 3: assert frac > disjoint + 1e-9
print('fractional = q+1+2q/3 confirmed; strict over disjoint when 3 does not divide q; Huffman bound = exact value in every case')
