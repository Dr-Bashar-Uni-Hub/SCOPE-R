"""Merge Phase 131 chunks; median per-sequence/stream time ratios with percentile-bootstrap 95% CIs
(10,000 resamples, seed 1), as in the manuscript."""
import csv, glob, os, random, statistics as st
H = os.path.dirname(os.path.abspath(__file__))
def boot(x, B=10000, seed=1):
    r = random.Random(seed); n = len(x); m = sorted(st.median([x[r.randrange(n)] for _ in range(n)]) for _ in range(B))
    return st.median(x), m[int(.025 * B)], m[int(.975 * B) - 1]
def load(tag):
    rows = []
    for f in sorted(glob.glob(os.path.join(H, 'results', tag, '**', 'sequences.csv'), recursive=True)): rows += list(csv.DictReader(open(f)))
    seen = {}; [seen.setdefault((r.get('regime', ''), r.get('seed', r.get('stream'))), r) for r in rows]
    return list(seen.values())
out = []
for tag, label in [('AO_S', '12/16'), ('AO_M', '16/24'), ('AO_L', '20/28'), ('AO_XL', '24/36'), ('AO_XXL', '32/44'),
                   ('heart_D12_overlap', 'Real 6 h'), ('heart_D16_overlap', 'Real 8 h')]:
    S = load(tag)
    if not S: continue
    a = [int(s['aostar_total_ns']) / int(s['mbr_total_ns']) for s in S]
    b = [int(s['bnb_total_ns']) / int(s['aostar_total_ns']) for s in S]
    m1, l1, h1 = boot(a); m2, l2, h2 = boot(b)
    row = dict(setting=label, n=len(S), mbr_vs_aostar=f'{m1:.2f}', mbr_vs_aostar_ci=f'[{l1:.2f}, {h1:.2f}]', mbr_wins=sum(x > 1 for x in a),
               aostar_vs_bnb=f'{m2:.2f}', aostar_vs_bnb_ci=f'[{l2:.2f}, {h2:.2f}]', aostar_wins_vs_bnb=sum(x > 1 for x in b))
    out.append(row)
    print(f"{label:9s} n={len(S):2d} | MBR vs AO*: {m1:.2f}x [{l1:.2f}, {h1:.2f}] wins {row['mbr_wins']}/{len(S)} | AO* vs fresh BnB: {m2:.2f}x [{l2:.2f}, {h2:.2f}] AO* faster in {row['aostar_wins_vs_bnb']}/{len(S)}")
with open(os.path.join(H, 'results', 'aostar_summary.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
