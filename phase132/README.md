# Phase 132 — Option B: deletion (subset-monotonicity) bounds after non-monotone updates

## Result in one paragraph
The deletion bound is **valid and frequently tight**, but **does not help MBR in practice**.
After a world-local update at hypothesis w, the bound for a state B containing w needs a cached
value for B \ {w}; such entries are almost never in the cache, because MBR's search did not visit
them. MBR's residual search after world-local updates is already small. On balance, Option B
changes node expansions by between −2.7% and +0.3% and makes updates 23–49% slower (lookup overhead). This is a
negative result, recorded here and not used in MBR.

## Theory (verified)
Subset monotonicity of total cost: for S ⊆ B and any model, |S|·V(S,t) ≤ |B|·V(B,t), and
V(S,t)=∞ ⇒ V(B,t)=∞ (restrict an optimal policy for B to S, skipping nodes that no longer split).
- `test_subset.py`: exhaustive check over all states of random small models.
  Seed 132001, 400 models: 716,925 state pairs, 321,192 infinity propagations,
  100,906 pairs with equality (bound attained), **no violation**.

## Exactness of MBRDel (`mbr_del.py`, `test_del.py`)
Four variants (K=1, K=4 recent hypotheses, Huffman heuristic, no temporal/no replay) checked
against exhaustive DP, the frozen fresh solver and the exact-rational oracle:
- mixed streams (seed 132101): 10,000 updates, 342 feasibility transitions, 1,630 rational checks — all exact
- outcome-heavy streams (seed 132201): 10,000 updates, 415 feasibility transitions, 1,680 rational checks — all exact

## Effect (probe, world-local streams: 60% outcome, 20% safety, 20% action-set; 24 updates)
| n/m | seed | expansions MBR / MBRDel / BnB | time MBR ÷ MBRDel (<1: MBRDel slower) | time BnB ÷ MBRDel |
|---|---|---|---|---|
| 20/28 | 0–3 | 752/732/3021; 496/496/2879; 1630/1617/7864; 521/520/1883 | 0.67–0.78 | 2.03–2.84 |
| 24/36 | 0–2 | 1719/1725/6328; 1012/989/6359; 1085/1056/6053 | 0.72–0.81 | 2.44–3.29 |

Diagnosis (n=20, 4 streams): of 38,724 deletion-bound lookups, the subset state B\{w} had an
exact cached value in 3.3% and a cached lower bound in 1.4%; otherwise only the heuristic is
available. MBR needs a median of 26 expansions per world-local update (mean 35.4, max 163),
so little search remains to be saved.
