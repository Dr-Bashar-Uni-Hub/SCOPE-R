# Phase 131 — best-first AO* baselines, fresh and incremental (Computers & Operations Research version)

**Manuscript Table 7 is produced by the five-solver runs** (`results/AO2_*`, `results/heart_D1{2,6}_overlap`; solvers mbr, bnb,
aostar, iaostar, exh — identical streams for all solvers of a run) → `results/aostar_summary_5solver.csv` (`analyze_ao2.py`).
Earlier four-solver runs without incremental AO* are kept in `results/AO_*` (`analyze_ao.py`, `aostar_summary.csv`).

| File | Purpose |
|---|---|
| `aostar.py` | Best-first AO* over the same belief-time state space, admissible heuristic (cheapest schedulable test; optional Huffman bound) and expected-cost Bellman recursion as MBR. Estimates are revised as max(old, one-step value), so they stay admissible; exact at termination. Run fresh after every update (baseline). |
| `test_aostar.py SEED N` | Exactness vs independent exhaustive DP (+ exact-rational oracle on small models), both heuristics, sequential updates incl. infeasible models. Seeds 131001 and 131002 × 300 instances × 25 models: **15,000 models exact (8,292 infeasible), 1,930 exact-rational checks.** |
| `IncAOStar` (in `aostar.py`) | **Incremental AO\***: keeps a value cache from its previous graph and transforms it with the same established rules as MBR (locality — exact values of unaffected states become fixed leaves; lower bounds after tightening; −δ after cost decreases; retained infeasibility); no replay upper bound, no structural certificate. |
| `test_iaostar.py SEED N MODE` | Seeds 131101 (mixed) and 131102 (feasible) × 200 instances × 40 updates: **16,000 updates exact, 562 feasibility transitions, 1,729 exact-rational checks**, both heuristics. |
| `bench_ao.py` | Adds AO* to the *unchanged* Phase 123/124 harnesses (same instances, stream generator, GC-controlled timing, oracle checks). Results in `results/AO_*` and `results/heart_D1{2,6}_overlap`. |
| `analyze_ao.py` | Median per-sequence/stream time ratios, bootstrap 95% CI (10,000 resamples, seed 1) → `results/aostar_summary.csv`. |
| `expansions_ao.py syn|heart` | Deterministic node-expansion totals for MBR, fresh BnB and fresh AO* on identical streams (stream generator as in Table 3) → `results/aostar_expansions_*.csv`. |

**Results (manuscript Table 7, five-solver runs).** MBR faster than both AO* variants in every sequence/stream: vs fresh AO*
2.03–2.70× (synthetic), 3.85–4.59× (Cleveland); vs incremental AO* 1.31–1.40× (synthetic), 1.55–1.82× (Cleveland). Incremental
vs fresh AO*: 1.38–1.88× (synthetic), 2.10–3.07× (Cleveland). Expansions (deterministic replay): incremental AO* within 11–38% of
MBR; fresh AO* 5–25% (synthetic) / 43–51% (Cleveland) fewer than fresh BnB. Fresh AO* vs fresh BnB time ratio 0.82–1.08.

**Stream note.** The Phase 123 harness draws the randomised solver order from the same generator as the update stream, so streams coincide across runs only when the number of solvers is equal (verified: the 24/36 AO* run reproduces the published Table 2 counts exactly, 74,216 / 20,038). Within a run, all solvers always see the identical stream.

**Bug found and fixed during verification.** A first AO* version marked a tip with no admissible test as infeasible *before* propagation, so its parents were never revised (caught by `test_aostar.py`: 3.25 reported for an infeasible model). Fixed before any timing run.

Regenerate:
```bash
python test_aostar.py 131001 300; python test_aostar.py 131002 300
for reg in balanced cost_dominated; do REGIME=$reg python bench_ao.py syn AO_S 12 16 6 24 mbr,bnb,aostar,exh; REGIME=$reg python bench_ao.py syn AO_M 16 24 6 24 mbr,bnb,aostar,exh; done
for reg in balanced cost_dominated; do for sd in 0 1 2 3 4; do REGIME=$reg SEEDS=$sd python bench_ao.py syn AO_L 20 28 5 24 mbr,bnb,aostar,exh; done; done
for reg in balanced cost_dominated; do for sd in 0 1 2 3; do REGIME=$reg SEEDS=$sd python bench_ao.py syn AO_XL 24 36 4 24 mbr,bnb,aostar,exh; done; done
for reg in balanced cost_dominated; do for sd in 0 1 2; do REGIME=$reg SEEDS=$sd python bench_ao.py syn AO_XXL 32 44 3 24 mbr,bnb,aostar; done; done
for st in 0 2 4; do START=$st python bench_ao.py heart 12 2 30 overlap mbr,bnb,aostar,exh; done; START=6 python bench_ao.py heart 12 1 30 overlap mbr,bnb,aostar,exh
for st in 0 2 4 6; do START=$st python bench_ao.py heart 16 2 30 overlap mbr,bnb,aostar,exh; done
python test_iaostar.py 131101 200 mixed; python test_iaostar.py 131102 200 feasible
# five-solver runs (Table 7): as above with tags AO2_* and solvers mbr,bnb,aostar,iaostar,exh (XXL: mbr,bnb,aostar,iaostar)
python analyze_ao2.py; python expansions_ao.py syn; python expansions_ao.py heart
```
