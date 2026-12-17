# Phase 133 — Engineering case: STAMP sample system (ARINC Research, 1985)

Source: W. R. Simpson, "Testability and Fault Diagnosis of Airline Avionics" (Figure 5 topology,
Table 7 test times and costs) and W. R. Simpson & J. R. Agre, "Adaptive Fault Isolation with
Learning" (11 equiprobable elements), ARINC Research Corporation, 1985. The source describes the
system as an illustrative sample system (derived from Cramer et al. 1982), not field data.

- `stamp_case.py` — encoding: 11 hypotheses (input, C1–C9, RTOK), 8 functional tests, test bad iff
  the failed element is upstream (single-failure assumption); ambiguity groups may be repaired by
  package replacement (overlapping acceptable-action sets).
- `check_trees.py` — re-derives the three published fault trees (Figs 7, 12, 13) from the
  encoding (every split as drawn, every leaf as labelled) and reproduces the printed average
  numbers of tests exactly (3.0, 3.125, 3.375).
- `exact.py` — exact optimal policies (BnB, checked against exhaustive DP).
- `replan.py` — replanning with source-motivated events; every value checked against exhaustive DP.

## Results
| Policy | E[cost] | E[time] | worst time | worst cost |
|---|---|---|---|---|
| Published, unweighted (Fig 7) | 536.36 | 60.45 | 80 | 800 |
| Published, cost-weighted (Fig 12) | 340.91 | 42.27 | 60 | 450 |
| Published, time-weighted (Fig 13) | 359.09 | 41.36 | 80 | 650 |
| Exact, cost-optimal | 331.82 | 41.36 | 60 | 450 |
| Exact, time-optimal | 350.00 | 40.45 | 80 | 650 |

Expectations over 11 equiprobable elements. Minimum expected time subject to a worst-case time
deadline D: infeasible for D < 60; 41.36 (D = 60–65), 40.91 (D = 70–75), 40.45 (D = 80).
Redesign (source deletes T2 and T5 as excess for isolation): deleting T5 leaves the optimum at
331.82 and MBR needs 0 expansions (untouched-policy certificate; fresh BnB 429); then deleting T2
raises it to 377.27 (+13.7%); MBR 29 expansions, fresh BnB 384.
Replanning: 40 streams × 30 events (deadline 70 and 80), 5,630 single-element updates, all exact;
total expansions MBR 71,099 vs fresh BnB 239,819 (3.37×); 87 events answered without search;
356 events end in a certified infeasible model.
