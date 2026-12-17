"""Engineering case: STAMP sample system (Simpson 1985; Simpson & Agre 1985, ARINC Research).

Sources (both in the ARINC 1985 compilation by W. R. Simpson):
  * Topology: "Testability and Fault Diagnosis of Airline Avionics", Figure 5 (sample system,
    derived from Cramer et al. 1982). Components C1..C9, test points T1..T8.
  * Test time and test cost: same paper, Table 7.
  * Hypotheses: 9 components, the input (fault indicated at T1) and RTOK (retest OK), with equal
    probability for the 11 elements ("Adaptive Fault Isolation with Learning", Table 1 / text).
Dependencies: a functional test at Tj is bad iff the failed element lies upstream of Tj
(single-failure assumption, as in STAMP). The feedback loop T5 -> C7 -> T7 -> C9 -> T5 places C3,
C7 and C9 upstream of T5, T4, T6, T7 and T8.
Acceptable actions: replace the failed component; the ambiguity groups {C3,C7,C9} and {C5,C8}
can also be repaired by replacing the group as one package, as the source recommends; the input
requires 'repair input'; RTOK requires 'return to service'.
"""
ELEMENTS = ['IN', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9', 'RTOK']
TESTS = ['T1', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'T8']
TIME = {'T1': 10, 'T2': 20, 'T3': 30, 'T4': 25, 'T5': 50, 'T6': 10, 'T7': 5, 'T8': 10}   # Table 7
COST = {'T1': 100, 'T2': 200, 'T3': 300, 'T4': 100, 'T5': 500, 'T6': 100, 'T7': 50, 'T8': 100}

# upstream element sets read from Figure 5
_LOOP = {'C3', 'C7', 'C9'}
UP = {}
UP['T1'] = {'IN'}
UP['T2'] = UP['T1'] | {'C1'}
UP['T3'] = UP['T2'] | {'C2'}
UP['T5'] = UP['T2'] | _LOOP            # C3 and C9 feed T5; C7 enters via T7 -> C9
UP['T7'] = UP['T5'] | {'C7'}
UP['T4'] = UP['T3'] | {'C4'} | UP['T5']
UP['T6'] = UP['T5'] | {'C6'}
UP['T8'] = UP['T4'] | {'C5'} | UP['T6'] | UP['T7'] | {'C8'}

# terminal actions
ACT = ['repl_C1', 'repl_C2', 'repl_C3', 'repl_C4', 'repl_C5', 'repl_C6', 'repl_C7', 'repl_C8', 'repl_C9',
       'pkg_379', 'pkg_58', 'repair_input', 'return_to_service']
def actions_of(e):
    if e == 'IN': return {'repair_input'}
    if e == 'RTOK': return {'return_to_service'}
    a = {'repl_' + e}
    if e in ('C3', 'C7', 'C9'): a.add('pkg_379')
    if e in ('C5', 'C8'): a.add('pkg_58')
    return a

class Model: pass

def build(deadline=None, unit=5, objective='cost', tests=None):
    """objective 'cost': c_s = Table 7 cost; 'time': c_s = Table 7 time.
    Delays are Table 7 times in slots of `unit` (all times are multiples of 5).
    deadline in the same units as Table 7 time (None = no deadline)."""
    tests = tests or TESTS
    p = Model(); p.n = len(ELEMENTS); p.m = len(tests); p.names = tests
    p.outcomes = [[1 if e in UP[t] else 0 for e in ELEMENTS] for t in tests]
    p.delay = [TIME[t] // unit for t in tests]
    total = sum(p.delay)
    p.deadline = total if deadline is None else deadline // unit
    p.wait = [[True] * p.n for _ in tests]
    p.cost = [float(COST[t] if objective == 'cost' else TIME[t]) for t in tests]
    p.actions = [sum(1 << ACT.index(a) for a in actions_of(e)) for e in ELEMENTS]
    return p
