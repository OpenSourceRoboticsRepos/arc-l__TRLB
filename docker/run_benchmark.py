#!/usr/bin/env python3
"""Headless benchmark of TRLB on the bundled instances (replication helper, not upstream).

Usage (inside the image, from the repo root):
  python docker/run_benchmark.py disk  [--configs 0.4:10,0.4:20] [--pairs 3] [--methods BST,ST,OS] [--timeout 60]
  python docker/run_benchmark.py stick [--configs 0.3:10,0.2:20] [--pairs 3] [--timeout 60]

For each (density, n) config, instance pairs (2k, 2k+1) of the bundled arrangements are
used as (start, goal), as in upstream run_experiments.py (which uses IDs [1,3] / [16,2]).
Each plan is validated by replaying it: every action must pick the object from its current
pose, place it inside the workspace without overlapping any other object, and the final
arrangement must equal the goal. Reports #actions, #buffer moves (actions - n),
running buffer (max objects simultaneously parked in buffers) and run time.
Pass criterion (exit 0): >= 70% of instances solved with a validated plan and no crashes.
Writes a CSV per mode and prints '[demo] <mode> SUMMARY' lines.
"""
import argparse
import csv
import math
import os
import sys
import time

import matplotlib
matplotlib.use('Agg')

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def run_with_timeout(job, timeout):
    """Run job() in a forked child (hard-killed after timeout s); returns (('ok', result) |
    ('timeout',) | ('error', msg), planning wall time measured in the child or timeout)."""
    import multiprocessing as mp
    ctx = mp.get_context('fork')
    q = ctx.Queue()

    def child():
        import io, contextlib
        try:
            t0 = time.time()
            with contextlib.redirect_stdout(io.StringIO()):
                r = job()
            q.put(('ok', [(a[0], tuple(a[1]), tuple(a[2])) for a in r], time.time() - t0))
        except Exception as e:  # noqa
            q.put(('error', '%s: %s' % (type(e).__name__, str(e)[:80]), time.time() - t0))

    p = ctx.Process(target=child)
    t0 = time.time()
    p.start()
    try:
        r = q.get(timeout=timeout)
    except Exception:
        p.kill() if hasattr(p, 'kill') else p.terminate()
        p.join()
        return ('timeout',), time.time() - t0
    p.join()
    return (r[0], r[1]), r[2]


def replay_disk(start, goal, actions, radius, H, W):
    cur = {k: tuple(v) for k, v in start.items()}
    inbuf, max_buf = set(), 0
    for i, (obj, p0, p1) in enumerate(actions):
        if math.hypot(cur[obj][0] - p0[0], cur[obj][1] - p0[1]) > 1e-3:
            return False, 'pick mismatch obj %s' % obj, max_buf
        if not (radius - 1e-3 <= p1[0] <= W - radius + 1e-3 and radius - 1e-3 <= p1[1] <= H - radius + 1e-3):
            return False, 'out of workspace obj %s' % obj, max_buf
        for o, q in cur.items():
            d = math.hypot(q[0] - p1[0], q[1] - p1[1])
            if o != obj and d < 2 * radius - 1e-3:
                return False, 'collision obj %s with %s (dist %.1f < 2r %.1f) at action %d/%d' % (
                    obj, o, d, 2 * radius, i + 1, len(actions)), max_buf
        cur[obj] = tuple(p1)
        if math.hypot(p1[0] - goal[obj][0], p1[1] - goal[obj][1]) > 1e-3:
            inbuf.add(obj)
        else:
            inbuf.discard(obj)
        max_buf = max(max_buf, len(inbuf))
    for o in goal:
        if math.hypot(cur[o][0] - goal[o][0], cur[o][1] - goal[o][1]) > 1e-3:
            return False, 'obj %s not at goal' % o, max_buf
    return True, 'ok', max_buf


def replay_stick(start, goal, actions, length, width, H, W):
    from shapely.geometry import Polygon, box
    from tools.util import poly_stick
    ws = box(0, 0, W, H)

    def poly(p):
        return Polygon(poly_stick([p[0], p[1]], p[2], length, width))

    def same(a, b):
        return math.hypot(a[0] - b[0], a[1] - b[1]) < 1e-3 and abs(a[2] - b[2]) < 1e-6

    cur = {k: tuple(v) for k, v in start.items()}
    inbuf, max_buf = set(), 0
    for (obj, p0, p1) in actions:
        if not same(cur[obj], p0):
            return False, 'pick mismatch obj %s' % obj, max_buf
        P = poly(p1)
        if P.difference(ws).area > 1e-3 * P.area:
            return False, 'out of workspace obj %s' % obj, max_buf
        for o, q in cur.items():
            if o != obj and P.intersection(poly(q)).area > 1e-3 * P.area:
                return False, 'collision obj %s with %s' % (obj, o), max_buf
        cur[obj] = tuple(p1)
        if not same(p1, goal[obj]):
            inbuf.add(obj)
        else:
            inbuf.discard(obj)
        max_buf = max(max_buf, len(inbuf))
    for o in goal:
        if not same(cur[o], goal[o]):
            return False, 'obj %s not at goal' % o, max_buf
    return True, 'ok', max_buf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['disk', 'stick'])
    ap.add_argument('--configs', default=None, help='comma list of density:n')
    ap.add_argument('--pairs', type=int, default=3)
    ap.add_argument('--methods', default='BST', help='disk only: BST,ST,OS (RBM-SP, no PP)')
    ap.add_argument('--pp', action='store_true', help='disk only: enable preprocessing (PP)')
    ap.add_argument('--timeout', type=int, default=60)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--out', default='/tmp/trlb_results')
    args = ap.parse_args()

    import random
    import numpy
    random.seed(args.seed)
    numpy.random.seed(args.seed)

    H = W = 1000
    mode_dir = os.path.join(REPO, '%s_experiments' % args.mode)
    sys.path.insert(0, mode_dir)
    os.chdir(mode_dir)
    from tools.util import generate_instance
    if args.mode == 'disk':
        from planner import TRLB_components_selector
        default = '0.3:10,0.4:10,0.4:20,0.4:30,0.5:20'
        methods = args.methods.split(',')
    else:
        from TRLB.Bi_Directional_Search_Tree_Optimization_Planner import Bi_Directional_Search_Tree_Planner
        default = '0.2:10,0.2:20,0.3:10,0.3:15'
        methods = ['BST']
    configs = [(float(c.split(':')[0]), int(c.split(':')[1])) for c in (args.configs or default).split(',')]

    os.makedirs(args.out, exist_ok=True)
    rows = []
    for method in methods:
        for (D, n) in configs:
            for k in range(args.pairs):
                ids = [2 * k, 2 * k + 1]
                import io, contextlib
                with contextlib.redirect_stdout(io.StringIO()):
                    inst = generate_instance(n, D, ids)
                status, nact, valid, why, rb = 'ok', -1, False, '', -1
                if args.mode == 'disk':
                    start, goal = inst
                    radius = math.sqrt(D * H * W / math.pi / n)
                    job = lambda: TRLB_components_selector(start, goal, H, W, radius, high_level=method,
                                                           primitive_plan='RBM', buffer_generation='SP',
                                                           robust_sampling=False, PP=args.pp).action_list
                else:
                    start, goal, ratio = inst
                    job = lambda: Bi_Directional_Search_Tree_Planner(start, goal, H, W, D, WL_ratio=ratio).action_list
                res, dt = run_with_timeout(job, args.timeout)
                if res[0] == 'timeout':
                    status = 'timeout'
                elif res[0] == 'error':
                    status = 'error'
                    why = res[1]
                else:
                    acts = res[1]
                    nact = len(acts)
                    if nact == 0 and any(start[o] != goal[o] for o in start):
                        status = 'no_solution'
                    else:
                        if args.mode == 'disk':
                            valid, why, rb = replay_disk(start, goal, acts, radius, H, W)
                        else:
                            length = math.sqrt(D * W * H / n / ratio)
                            valid, why, rb = replay_stick(start, goal, acts, length, ratio * length, H, W)
                        status = 'ok' if valid else 'invalid'
                row = dict(mode=args.mode, method=('RBM-SP-%s%s' % (method, '-PP' if args.pp else '')) if args.mode == 'disk' else 'RBM-SP-BST',
                           density=D, n=n, ids='%d-%d' % tuple(ids), status=status, actions=nact,
                           buffer_moves=(nact - n) if nact >= 0 else -1, running_buffer=rb,
                           time_s=round(dt, 3), note=why)
                rows.append(row)
                print('[run] %-6s %-16s D=%.1f n=%3d ids=%-5s %-10s actions=%4d buf_moves=%3d RB=%2d time=%8.3fs %s'
                      % (row['mode'], row['method'], D, n, row['ids'], status, nact, row['buffer_moves'], rb, dt,
                         why if status != 'ok' else ''), flush=True)

    with open(os.path.join(args.out, '%s_results.csv' % args.mode), 'w') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)

    print('\n[demo] %s SUMMARY (method, D, n: success, mean actions, mean actions/n, mean RB, mean time)' % args.mode)
    allok = True
    keys = []
    for r in rows:
        kk = (r['method'], r['density'], r['n'])
        if kk not in keys:
            keys.append(kk)
    for kk in keys:
        rs = [r for r in rows if (r['method'], r['density'], r['n']) == kk]
        ok = [r for r in rs if r['status'] == 'ok']
        if len(ok) < len(rs):
            allok = False
        if ok:
            ma = sum(r['actions'] for r in ok) / len(ok)
            print('[demo]   %-16s D=%.1f n=%3d  success %d/%d  actions %.1f  (%.2f x n)  RB %.1f  time %.3fs'
                  % (kk[0], kk[1], kk[2], len(ok), len(rs), ma, ma / kk[2],
                     sum(r['running_buffer'] for r in ok) / len(ok), sum(r['time_s'] for r in ok) / len(ok)))
        else:
            print('[demo]   %-16s D=%.1f n=%3d  success 0/%d' % (kk[0], kk[1], kk[2], len(rs)))
    nok = sum(r['status'] == 'ok' for r in rows)
    ninv = sum(r['status'] == 'invalid' for r in rows)
    nto = sum(r['status'] == 'timeout' for r in rows)
    nerr = sum(r['status'].startswith('error') for r in rows)
    print('[demo] %s: %d/%d instances solved with validated plans (timeouts %d, invalid plans %d, errors %d)'
          % (args.mode, nok, len(rows), nto, ninv, nerr))
    # pass: >= 70 %% of the instances solved with a validated plan within the time limit, and no crashes
    return 0 if (nok >= 0.7 * len(rows) and nerr == 0) else 1

if __name__ == '__main__':
    sys.exit(main())
