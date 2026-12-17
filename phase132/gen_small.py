"""Small random model generator (same family as phase123/test_exact.py)."""
import random
class P: pass
def gen(r, n, m, K=4):
    p = P(); p.n = n; p.m = m; p.deadline = r.randint(3, 9)
    p.actions = [(1 << r.randrange(K)) | ((1 << r.randrange(K)) if r.random() < .3 else 0) for _ in range(n)]
    p.outcomes = [[r.randrange(2) for _ in range(n)] for _ in range(m)]
    p.delay = [r.choice([1, 1, 2, 3, 4, 5]) for _ in range(m)]
    p.wait = [[r.random() > .06 for _ in range(n)] for _ in range(m)]
    p.cost = [float(r.choice([0, 1, 2, 3, 5, 8, 13])) for _ in range(m)]
    return p
