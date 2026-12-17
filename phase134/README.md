# Phase 134 — FPR-11–FPR-20 scientific recovery campaign (falsification first)

Baseline frozen: AMAI manuscript and repository v1.2.0 are unchanged by this phase.
Rule: actively try to falsify each proposed contribution, audit prior art, keep negative results.

## Summary of decisions

| # | Proposed contribution | Validity | Usefulness | Originality | Decision |
|---|---|---|---|---|---|
| 1 | Unit-cost, feasible-to-feasible reoptimization hardness (optimal predecessor supplied) | Proof checked; chain verified computationally (see below) | Removes the "infeasible predecessor" qualification of Proposition 6 | Standard reoptimization-hardness technique (Böckenhauer et al. 2008); new element is a feasibility-preserving chain for decision trees | **GO** (replace Proposition 6; modest) |
| 2 | Residual-cost theorem F(B,t) ≥ L(S) + (\|B\|−\|S\|)c0 and cost-gap decomposition | Valid (309,256 checks; decomposition exact on 8,175 states) **only if** the cache time t' ≤ t (20,816 violations otherwise) or the deadline cannot bind | See items 6–7 | Elementary; strengthens Proposition 7 by (\|B\|−\|S\|)c0 | **GO as a remark** (strengthened Prop. 7 with the time condition) |
| 3 | Fractional packing H_FPR and its LP dual | Valid; primal = dual on all 8,175 checks | LP beat the best single subset in 34/8,175 random families and beat greedy disjoint packing in 6/1,848 natural states | Hypothesis-level analogue of post-hoc optimization (Pommerening, Röger & Helmert 2013) / additive abstraction heuristics; LP duality not novel | **NO-GO** |
| 4 | Strict-dominance family (q unaffected + 1 updated) | Arithmetic confirmed for q = 3..9 (single q+3, disjoint q+1+2⌊q/3⌋, fractional q+1+2q/3; strict when 3∤q) | **Falsified as evidence of usefulness**: the existing Huffman bound (Prop. 1) equals the exact optimum in every case (e.g. q=9: subset bounds ≤ 16, exact 34) | Constructed cache, not natural | **NO-GO** |
| 5 | Dual ceiling z_w = max a_i/\|S_i\| | Valid (≥ LP in every check; ≤ Σa_i, strictly in 637/8,175) | Only useful if LP is used (item 3 NO-GO) | Elementary dual feasibility | **NO-GO** (keep as note) |
| 6a | MBR-Del (existing) | Exact (phase132) | −2.7%..+0.3% expansions, 23–49% slower | — | NO-GO (already recorded) |
| 6b | Natural residual packing over old sub-policy descendants (MBRPack, disjoint ⇒ LP-optimal) | Exact on 20,000 updates (748 feasibility transitions, 3,140 rational checks) | 0.4–1.8% fewer expansions, 15–27% slower; raises bound above heuristic in 16% of bounded states; median gap closed 0% (mean 11%) | — | **NO-GO** |
| 6c | MBR-G: greedy disjoint packing over ALL cached subsets, checked before expansion | Exact on 20,000 updates (660 feasibility transitions, 3,010 rational checks) | **12.5–18.6% fewer expansions but 12–47% slower**, worsening with size (n=20: 1.13×, 24: 1.12×, 32: 1.32×, 40: 1.47× time) — subset-query cost grows with the cache | — | **NO-GO** (positive expansion result kept as a finding) |
| 6d | FPR-LP / FPR-Dual | — | Dominated by 6c (LP > greedy in 6/1,848 states) | — | **NO-GO** (not implemented further) |
| 6e | ARC: Q_F(B,t,s) ≥ \|B\|c_s + Σ_y H(B_y, t+τ_s) | Valid | **Not a distinct mechanism**: MBR/BnB already evaluate every candidate test with exactly this Bellman action bound from child lower bounds (`phase123/mbr.py`, candidate loop: `q = cost + (|x|·lb(x) + |y|·lb(y))/|B|`). Any improved H is applied there automatically. | Standard Bellman / AO* action bound | **NO-GO** |

## Evidence (scripts and outputs)

- `hardness_check.py` — the chain [0|Q] → [Y|Q] → [Y|0] on random feasible identification instances
  (unit costs, distinct actions, non-binding deadline): every intermediate instance feasible, start value
  (n−1)(n+2)/(2n), final value = original optimum, ≤ nm+n−1 single-entry steps. Result: 5,000 instances (seed 134002), every intermediate feasible, start value and final value confirmed (`results/hardness.txt`).
- `bounds_check.py 134101 60` — all states of 60 random small models with deadlines, safety, zero-cost tests
  (30% of models), overlapping actions: residual theorem 309,256 checks; cost-gap decomposition (excluded-
  hypothesis cost + removed-test cost + restricted-policy suboptimality, each ≥ 0) exact on 8,175 states;
  packing ≤ F on 8,175 random families; primal = dual; dual ceiling valid; 3,928 states with c0 = 0;
  20,816 violations when a cache entry from a LATER time is used (time condition is necessary).
- `dominance_family.py` — item 4 table, including exact value and Huffman bound.
- `mbr_pack.py`, `test_pack.py`, `probe_pack.py` (→ `results/probe_pack.csv`) — item 6b.
- `availability.py` — on 1,848 states MBR expands after world-local updates: 52.4% have ≥1 usable cached subset
  (median 1, max 21); share of heuristic-to-optimum gap closed: single subset median 0.057 / mean 0.203,
  greedy disjoint and LP median 0.093 / mean 0.222.
- `prune_potential.py` — optimistic pruning potential of greedy packing from the cache at the start of each
  update's search, index cost not charged: 19.5% of world-local expansions (7,215 total).
- `mbr_g.py`, `test_g.py`, `probe_g.py` (→ `results/probe_g*.csv`) — item 6c with full cost charged.

Streams: `gen_hard.Inst(n, m, 132000+seed, deadline=10)`, update rng `Random(seed+7)`, world-local mix
60% outcome / 20% safety / 20% action-set, 24 updates per stream (same as phase132).

## Why the algorithmic line fails
After a world-local update MBR's remaining search is small (median 26 expansions at n=20) and each update
takes about 1 ms. Subset bounds can remove up to about a fifth of that search, but finding cached subsets of a
belief is a subset-query problem whose cost grows with the cache; at every size tested the query cost exceeds
the saving, and the gap widens with n. A specialised subset index might change this; we found no index whose
cost would plausibly be below the ~0.1 ms per update that the saved expansions are worth at these sizes.

## Item 1 — theorem and proof (for the next manuscript revision)

**Restricted class.** Uniform prior; unit test costs; unit delays with a non-binding deadline; every test
waiting-safe for every hypothesis; pairwise distinct singleton acceptable-action sets (identification).

**REOPT.** Input: a feasible instance I, an optimal policy for I, and a feasible instance I' that differs from
I in one outcome entry. Output: an optimal policy for I'.

**Theorem.** Unless P = NP, REOPT has no polynomial-time algorithm, even within the restricted class.

**Proof.** Let Y (n hypotheses, m tests) be an identification instance in which every pair of hypotheses is
separated by some test; such instances are NP-hard to solve optimally (Hyafil & Rivest 1976: uniform weights,
unit costs, expected number of tests; their construction contains singleton tests and is therefore feasible;
separability is checkable in polynomial time in any case). Add n−1 auxiliary tests q_1..q_{n−1} with
q_i(w) = 1 iff w = i, and let I_0 = [0 | Q]. In I_0 the zero columns never split a belief, so every policy is a
chain of singleton tests, all with total cost Σ_{i<n} i + (n−1), i.e. expected cost (n−1)(n+2)/(2n); an optimal
policy for I_0 is therefore known in closed form. Set the entries of Y one at a time (at most nm steps; every
intermediate instance contains Q and is feasible), then clear the single nonzero entry of each q_i (n−1 steps;
every intermediate instance contains Y and is feasible). The final instance [Y | 0] has the same admissible
splitting tests as Y, because zero columns never split, so its optimal policies and value coincide with
those of Y. Calling a REOPT algorithm along the chain, supplying at each step the optimal policy returned at the
previous step (at most n−1 internal nodes, hence polynomial size), would compute an optimal policy for Y with
at most nm + n − 1 polynomial-time calls. ∎

**Type of reduction.** Polynomial-time Turing reduction (adaptive oracle calls along the chain). No many-one
reduction is claimed. The technique is the standard one of Böckenhauer, Hromkovič, Mömke & Widmayer (2008);
the problem-specific element is a chain whose every instance is feasible, which removes the qualification in
the current Proposition 6 (infeasible predecessor instances) and strengthens it to unit costs with an optimal
predecessor policy supplied.
