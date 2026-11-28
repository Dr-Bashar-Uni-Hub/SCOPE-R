"""Five-solver runs (MBR, fresh BnB, fresh AO*, incremental AO*, exhaustive DP; identical streams within each run):
median per-sequence/stream time ratios with percentile-bootstrap 95% CIs (10,000 resamples, seed 1)."""
import csv, glob, os, random, statistics as st
H = os.path.dirname(os.path.abspath(__file__))
def boot(x, B=10000, seed=1):
    r = random.Random(seed); n = len(x); m = sorted(st.median([x[r.randrange(n)] for _ in range(n)]) for _ in range(B))
    return st.median(x), m[int(.025 * B)], m[int(.975 * B) - 1]
def load(tag):
    rows = []
    for f in sorted(glob.glob(os.path.join(H, 'results', tag, '**', 'sequences.csv'), recursive=True)): rows += list(csv.DictReader(open(f)))
    seen = {}
    for r in rows: seen[(r.get('regime', ''), r.get('seed', r.get('stream')))] = r
    return list(seen.values())
out = []
for tag, label in [('AO2_S', 'Syn. 12/16'), ('AO2_M', 'Syn. 16/24'), ('AO2_L', 'Syn. 20/28'), ('AO2_XL', 'Syn. 24/36'), ('AO2_XXL', 'Syn. 32/44'),
                   ('heart_D12_overlap', 'Real, 6 h'), ('heart_D16_overlap', 'Real, 8 h')]:
    S = load(tag); assert S and 'iaostar_total_ns' in S[0], tag
    R = lambda a, b: [int(s[a + '_total_ns']) / int(s[b + '_total_ns']) for s in S]
    row = {'setting': label, 'n': len(S)}
    for name, (a, b) in {'mbr_vs_fresh_aostar': ('aostar', 'mbr'), 'mbr_vs_inc_aostar': ('iaostar', 'mbr'),
                         'inc_vs_fresh_aostar': ('aostar', 'iaostar'), 'bnb_vs_fresh_aostar': ('bnb', 'aostar')}.items():
        x = R(a, b); m, lo, hi = boot(x)
        row[name] = f'{m:.2f}× [{lo:.2f}, {hi:.2f}]'; row[name + '_wins'] = sum(v > 1 for v in x)
    out.append(row)
    print(f"{label:11s} n={len(S):2d} | MBR vs fresh AO* {row['mbr_vs_fresh_aostar']} ({row['mbr_vs_fresh_aostar_wins']}) | MBR vs inc AO* {row['mbr_vs_inc_aostar']} "
          f"({row['mbr_vs_inc_aostar_wins']}/{len(S)}) | inc vs fresh AO* {row['inc_vs_fresh_aostar']} | BnB vs fresh AO* {row['bnb_vs_fresh_aostar']}")
with open(os.path.join(H, 'results', 'aostar_summary_5solver.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
