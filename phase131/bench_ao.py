"""Phase 131: AO* added to the unchanged Phase 123/124 benchmark harnesses (same instances, update streams,
timing protocol and oracle checks as Tables 2 and 6). Results are written to phase131/results/.
Usage: python bench_ao.py syn TAG n m seeds steps solvers   (env REGIME/SEEDS for chunking, as bench.py)
       python bench_ao.py heart D streams steps solvers       (env START for chunking, as bench_heart.py)"""
import sys, os
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H, os.path.join(H, '../phase123'), os.path.join(H, '../phase124'), os.path.join(H, '../phase122/repro121')]
from aostar import AOStar, IncAOStar
mode = sys.argv[1]
if mode == 'syn':
    import bench as B
    B.MAKERS['aostar'] = lambda p: AOStar(p)
    B.MAKERS['iaostar'] = lambda p: IncAOStar(p)
    B.H = H
    sys.argv = ['bench.py'] + sys.argv[2:]
    B.main()
else:
    sys.argv = ['bench_heart.py'] + sys.argv[2:]
    import bench_heart as BH
    BH.MAK['aostar'] = AOStar
    BH.MAK['iaostar'] = IncAOStar
    BH.H = H
    BH.main()
