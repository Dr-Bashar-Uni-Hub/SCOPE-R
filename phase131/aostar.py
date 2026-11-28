"""Phase 131 — best-first AO* baseline for exact diagnostic test selection.

Same model, state space (B, t), admissible heuristic and expected-cost Bellman recursion as phase123
(exhaustive / BnB / MBR). Classical AO* for acyclic AND/OR graphs (Martelli & Montanari 1978;
Pattipati & Alexandridis 1990; Mahanti & Bagchi 1985):
  * explicit graph; a node's estimate f starts at the admissible heuristic h;
  * repeat: follow marked connectors from the root to an unexpanded, unsolved tip of the current best
    partial solution graph; expand it (create children for every admissible test); revise f and the
    marked connector bottom-up, propagating only to parents whose marked connector contains the node;
  * stop when the root is solved. f is revised as max(old f, best one-step value): both are valid lower
    bounds, so f never decreases and stays admissible; at termination f(root) is the exact optimum.
Infeasible states receive f = +inf and are solved. Fresh AO* is run after every update (no reuse),
like fresh BnB; it is a baseline, not a proposed method.
"""
import math
import os, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(H, '../phase123')]
from mbr import Compiled, CompiledH, INF

EPS = 1e-12


class Node:
    __slots__ = ('b', 't', 'f', 'expanded', 'solved', 'conns', 'mark', 'parents', 'terminal')

    def __init__(self, b, t, f, terminal):
        self.b, self.t, self.f = b, t, f
        self.expanded = terminal
        self.solved = terminal
        self.terminal = terminal
        self.conns = []        # list of (cost, s, child_x, child_y, wx, wy)
        self.mark = None
        self.parents = set()


class AOStar:
    def __init__(self, p, huffman=False):
        self.p = p
        self.huffman = huffman
        self.expanded = 0
        self.value = self._solve()

    def compile(self):
        self.c = CompiledH(self.p) if self.huffman else Compiled(self.p)

    def _node(self, b, t):
        k = (b, t)
        n = self.G.get(k)
        if n is None:
            term = self.c.terminal(b)
            n = Node(b, t, 0.0 if term else self.c.h(b, t), term)
            if not term and n.f == INF:          # nothing schedulable: proven infeasible
                n.expanded = n.solved = True
            self.G[k] = n
        return n

    def _expand(self, n):
        c = self.c
        self.expanded += 1
        n.expanded = True
        b, t = n.b, n.t
        nb = b.bit_count()
        for s in range(c.m):
            t2 = t + c.delay[s]
            if t2 > c.D or b & ~c.safe[s]:
                continue
            x = b & c.pos[s]
            y = b ^ x
            if not x or not y:
                continue
            nx, ny = self._node(x, t2), self._node(y, t2)
            nx.parents.add(n); ny.parents.add(n)
            n.conns.append((c.cost[s], s, nx, ny, x.bit_count() / nb, y.bit_count() / nb))

    def _revise(self, n):
        """Recompute f, mark and solved status of n; return True if anything relevant changed."""
        if n.terminal:
            return False
        best, bc = INF, None
        for conn in n.conns:
            cs, s, nx, ny, wx, wy = conn
            q = cs + wx * nx.f + wy * ny.f if nx.f < INF and ny.f < INF else INF
            if q < best - EPS or bc is None:
                if q < best - EPS or (bc is None):
                    best, bc = q, conn
        newf = max(n.f, best) if n.conns else INF
        if best == INF:
            newf = INF
        solved = (newf == INF) or (bc is not None and bc[2].solved and bc[3].solved)
        changed = (abs(newf - n.f) > EPS if newf < INF and n.f < INF else newf != n.f) or solved != n.solved or bc is not n.mark
        n.f, n.mark, n.solved = newf, bc, solved
        return changed

    def _propagate(self, start):
        stack = [start]
        while stack:
            n = stack.pop()
            if self._revise(n):
                for par in n.parents:
                    m = par.mark
                    if m is not None and (m[2] is n or m[3] is n):
                        stack.append(par)
                    elif par.f < INF and n.f < INF and m is None:
                        stack.append(par)

    def _tip(self, root):
        """Unexpanded, unsolved node of the current best partial solution graph (DFS along marks;
        the child with the larger probability weight is explored first)."""
        stack = [root]
        seen = set()
        while stack:
            n = stack.pop()
            if id(n) in seen or n.solved:
                continue
            seen.add(id(n))
            if not n.expanded:
                return n
            m = n.mark
            if m is None:
                continue
            a, b2 = (m[2], m[3]) if m[4] >= m[5] else (m[3], m[2])
            stack.append(b2); stack.append(a)
        return None

    def _solve(self):
        self.compile()
        self.G = {}
        root = self._node((1 << self.p.n) - 1, 0)
        self.root = root
        while not root.solved:
            tip = self._tip(root)
            if tip is None:                      # defensive: should not happen
                break
            self._expand(tip)
            self._propagate(tip)            # _revise sets f = +inf and solved when tip has no admissible test
        return root.f

    # fresh re-solve after every update (baseline semantics, identical to BnB.update)
    def update(self, kind, s, w):
        self.value = self._solve()


class IncAOStar(AOStar):
    """Incremental best-first AO*: keeps a value cache from the previous search graph and transforms it with the
    same ESTABLISHED reuse rules as MBR before re-searching best-first:
      * world-local update at w (outcome / waiting safety / acceptable actions): states with w not in B keep their
        exact solved values (Lemma 1) and become fixed leaves; states containing w keep their estimate as a lower bound
        only after a tightening update (safety removal, region shrink; Lemma 2), otherwise they are dropped;
      * cost increase / delay increase (tightening): all estimates kept as lower bounds (Lemma 2);
      * cost decrease by delta: estimates lowered by delta and kept as lower bounds (Lemma 4);
      * delay decrease: everything dropped (no valid bound survives);
      * proven infeasibility (+inf) is kept as exact under cost changes and tightening (feasibility cannot improve).
    No replay upper bound and no structural certificate (the established-reuse configuration of Section 7.3)."""

    def __init__(self, p, huffman=False):
        self.cache = {}
        super().__init__(p, huffman)
        self._snapshot()

    def _snapshot(self):
        p = self.p
        self.o_cost, self.o_delay = list(p.cost), list(p.delay)
        self.o_wait = [list(r) for r in p.wait]
        self.o_actions = list(p.actions)
        self.o_outcomes = [list(r) for r in p.outcomes]

    def _node(self, b, t):
        k = (b, t)
        n = self.G.get(k)
        if n is not None:
            return n
        if k in self.cache and not self.c.terminal(b):
            f0, exact = self.cache[k]
            if exact:                                   # exact value carried over: fixed leaf, never re-expanded
                n = Node(b, t, f0, True)
                self.G[k] = n
                return n
            n = Node(b, t, max(self.c.h(b, t), f0), False)
            if n.f == INF:
                n.expanded = n.solved = True
            self.G[k] = n
            return n
        return super()._node(b, t)

    def _solve(self):
        v = super()._solve()
        self.cache = {k: (n.f, n.solved) for k, n in self.G.items() if not n.terminal or n.f > 0}
        return v

    def update(self, kind, s, w):
        p = self.p
        old, new = {}, {}
        bw = 1 << w
        if kind == 'cost':
            d = p.cost[s] - self.o_cost[s]
            for k, (f, ex) in self.cache.items():
                if f == INF: new[k] = (INF, ex)
                elif d >= 0: new[k] = (f, False)
                elif f + d > 0: new[k] = (f + d, False)
        elif kind == 'delay':
            if p.delay[s] >= self.o_delay[s]:
                for k, (f, ex) in self.cache.items():
                    new[k] = (f, ex) if f == INF else (f, False)
        else:
            if kind == 'wait':
                tight = self.o_wait[s][w] and not p.wait[s][w]
            elif kind == 'viability':
                tight = (p.actions[w] & ~self.o_actions[w]) == 0
            else:
                tight = False                           # outcome change: non-monotone
            for k, (f, ex) in self.cache.items():
                if not (k[0] & bw):
                    new[k] = (f, ex)                    # Lemma 1: unaffected
                elif tight:
                    new[k] = (f, ex) if f == INF else (f, False)
        self.cache = new
        self.value = self._solve()
        self._snapshot()
