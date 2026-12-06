---
venue: ICRA
year: 2022
repo: arc-l__TRLB
url: https://github.com/arc-l/TRLB
commit: 447ed45
paper: Fast High-Quality Tabletop Rearrangement in Bounded Workspace
languages: Python
ros: none
upstream_docker: none
replication_files: CLAUDE.md, Dockerfile, .dockerignore, docker/run_demo.sh, docker/run_benchmark.py, docker/stubs/gurobipy.py
base_image: python:3.6-slim-bullseye
gpu_required: "no"
data: bundled (disk and stick arrangement JSONs in the repo)
demo: "headless benchmark on bundled instances (3 start/goal pairs per config): disk RBM-SP-{BST,ST,OS} for n=20-100 at D=0.3-0.5, disk RBM-SP-BST-PP for D=0.5 n=50/60, stick RBM-SP-BST for n=10-20 at D=0.2-0.4; every plan is checked by replay"
run_command: docker build --progress=plain -t osrr/arc-l__trlb:demo . && docker run --rm --name osrr_trlb osrr/arc-l__trlb:demo
result: success
result_detail: disk 46/54 solved within 30 s (all 8 timeouts at D=0.5 n=50 or D=0.4 n=100), actions 1.02-1.18 x n at D<=0.4 in <0.6 s; disk PP 6/6 at D=0.5 n=50/60 in ~0.02 s (~1.9 x n actions); stick 15/15 (1.13-1.78 x n actions, <=4 s); all returned plans valid in the final run; PASS
fixes: gurobipy (licensed, imported at module level) replaced by a stub, the sampling buffer generation (SP) is always used; setup.py skipped (uses pip._internal and gurobipy), deps pip-installed with the pinned versions; MPLBACKEND=Agg; new headless benchmark/validator script (the upstream run_experiments.py waits for keyboard input before the animation); per-instance timeout in a forked child that is killed (SIGALRM did not interrupt some planner runs)
image_size: 251 MB
build_minutes: 1
work_minutes: 55
date: "2026-12-05"
---

## Summary
TRLB plans pick-and-place sequences for tabletop object rearrangement with lazy buffer allocation, and it is pure Python. The repo has no Docker files, so I added a Python 3.6 image with the pinned dependencies. Gurobi is not used: the `gurobipy` import is satisfied by a stub that raises if it is ever called, and buffer allocation always uses sampling (SP). The default container runs a headless benchmark on the bundled instances. It covers cylinders (disks) and cuboids (sticks), checks every returned plan by replaying it, and reports success, number of actions, buffer moves, running buffer and run time. The whole demo takes about 5 minutes on CPU. The planner is fast and plans are close to n actions at low and medium density, which matches the paper's claims. Dense disk instances (D=0.5) are hard without preprocessing and easy with it, which also matches the paper.

## Repository
- `main` branch (ICRA 2022 code; I did not switch branches), HEAD 447ed45.
- `disk_experiments/`: `planner.py` (`TRLB_components_selector`: high level BST/ST/OS, primitive plan RBM/TBM/RO, buffer generation SP/OPT, PP preprocessing), the planner modules, the fmRS baseline, and 20 instances per (D, n) in `arrangements/`.
- `stick_experiments/`: cuboids, with RBM-SP-BST only, plus the fmRS baseline and instances at D=0.2/0.3/0.4.
- `run_experiments.py` in each folder: one example (disk: n=10 D=0.4 IDs [1,3]; stick: n=10 D=0.3 IDs [16,2]), then plots and an interactive animation.

## Steps
1. Read the README, requirements and entry points. `requirements.txt` pins numpy 1.18.5, matplotlib 2.2.4, ujson 4.0.2, Shapely 1.7.1 and gurobipy 9.1.2. `setup.py` parses it through `pip._internal`. `buffer_allocation/Buffer_Generation.py` runs `import gurobipy` at module level, and almost every local planner imports that module, even though it is only used for `buffer_generation='OPT'`.
2. Dockerfile: `python:3.6-slim-bullseye`, pip-installing the four pinned packages (cp36 manylinux wheels exist, so nothing is compiled). Instead of `pip install -e .` and gurobipy, `docker/stubs/gurobipy.py` is on `PYTHONPATH`, and its `Model()` raises. The build takes under a minute and the image is 251 MB.
3. Upstream scripts: `disk_experiments/run_experiments.py` prints `number of actions: 12` and stick prints `number of actions: 12`. Both then stop at `input("Press <ENTER> to start animation")`, which gives `EOFError` without a TTY. So the planning part works, but these scripts are not suitable as a headless demo.
4. Wrote `docker/run_benchmark.py`:
   - It loads instance pairs (2k, 2k+1) through the upstream `generate_instance`.
   - It runs the planner and replays the plan. Each pick must match the object's current pose; each place must stay in the workspace and not overlap (for disks, centre distance >= 2r; for sticks, shapely polygon intersection area); the final state must equal the goal.
   - It reports actions, buffer moves (actions - n), running buffer (the most objects parked off-goal at the same time) and time, and writes a CSV.
5. First large run with a SIGALRM timeout: the instance disk ST D=0.4 n=100 ids 4-5 ran for more than 4 CPU minutes and grew to 1.7 GB despite the 60 s alarm (the signal was apparently not delivered, probably inside long C-level work). I killed my container. Fix: each instance now runs in a forked child that is killed at the timeout.
6. Full run #1 (30 s limit): one plan came back **invalid**: disk RBM-SP-BST, D=0.5 n=50 ids 4-5, `collision obj 44 with 9`. I re-ran that config with seeds 1-3 (9 runs): all valid (71-82 actions, 4-27 s, one timeout). So an invalid plan is a rare, random-dependent event in the upstream BST planner (or in its plan post-processing that merges and removes actions); I did not debug it further. The validator now prints the overlap distance, and invalid plans are counted in the summary.
7. Pass criterion: at least 70 % of the instances in each mode solved with a validated plan within the time limit, and no crashes. Full run #2 below: PASS, 0 invalid plans.

## Result
Final run (`docker run --rm --name osrr_trlb osrr/arc-l__trlb:demo`, 4m49s, 30 s per-instance limit, 3 instance pairs per config). RB is the running buffer.
```
[demo]   RBM-SP-BST       D=0.3 n= 20  success 3/3  actions 22.0  (1.10 x n)  RB 1.0  time 0.002s
[demo]   RBM-SP-BST       D=0.4 n= 20  success 3/3  actions 21.0  (1.05 x n)  RB 1.0  time 0.002s
[demo]   RBM-SP-BST       D=0.4 n= 50  success 3/3  actions 58.3  (1.17 x n)  RB 2.7  time 0.100s
[demo]   RBM-SP-BST       D=0.5 n= 50  success 2/3  actions 71.0  (1.42 x n)  RB 9.0  time 4.422s
[demo]   RBM-SP-BST       D=0.3 n=100  success 3/3  actions 102.3  (1.02 x n)  RB 1.3  time 0.009s
[demo]   RBM-SP-BST       D=0.4 n=100  success 2/3  actions 108.5  (1.08 x n)  RB 2.0  time 0.036s
[demo]   RBM-SP-ST        D=0.4 n= 50  success 3/3  actions 59.0  (1.18 x n)  RB 2.7  time 0.061s
[demo]   RBM-SP-ST        D=0.5 n= 50  success 2/3  actions 66.5  (1.33 x n)  RB 7.5  time 13.860s
[demo]   RBM-SP-ST        D=0.4 n=100  success 2/3  actions 106.0  (1.06 x n)  RB 2.0  time 0.026s
[demo]   RBM-SP-OS        D=0.4 n= 50  success 3/3  actions 57.3  (1.15 x n)  RB 2.7  time 0.587s
[demo]   RBM-SP-OS        D=0.5 n= 50  success 0/3
[demo]   RBM-SP-OS        D=0.4 n=100  success 2/3  actions 108.5  (1.08 x n)  RB 2.0  time 0.040s
[demo] disk: 46/54 instances solved with validated plans (timeouts 8, invalid plans 0, errors 0)
[demo]   RBM-SP-BST-PP    D=0.5 n= 50  success 3/3  actions 99.3  (1.99 x n)  RB 41.7  time 0.018s
[demo]   RBM-SP-BST-PP    D=0.5 n= 60  success 3/3  actions 113.3  (1.89 x n)  RB 46.7  time 0.019s
[demo] disk: 6/6 instances solved with validated plans (timeouts 0, invalid plans 0, errors 0)
[demo]   RBM-SP-BST       D=0.2 n= 10  success 3/3  actions 12.0  (1.20 x n)  RB 1.0  time 0.009s
[demo]   RBM-SP-BST       D=0.2 n= 20  success 3/3  actions 22.7  (1.13 x n)  RB 1.3  time 0.022s
[demo]   RBM-SP-BST       D=0.3 n= 10  success 3/3  actions 12.7  (1.27 x n)  RB 1.3  time 0.138s
[demo]   RBM-SP-BST       D=0.3 n= 20  success 3/3  actions 26.0  (1.30 x n)  RB 2.0  time 0.097s
[demo]   RBM-SP-BST       D=0.4 n= 20  success 3/3  actions 35.7  (1.78 x n)  RB 6.0  time 2.148s
[demo] stick: 15/15 instances solved with validated plans (timeouts 0, invalid plans 0, errors 0)
[demo] RESULT: PASS
```
The 8 timeouts were D=0.5 n=50 ids 0-1 (BST, ST, OS), ids 2-3 and 4-5 (OS only), and D=0.4 n=100 ids 4-5 (all three methods).

**Comparison with the paper.** The paper's figures were checked only through the arXiv text (2110.12325); per-cell values are only in plots I could not read. The paper uses 30 instances per point and a 300 s limit; this run uses 3 instances and 30 s.
- Paper: TRLB "can solve dense 60-object instances in an average of 0.3 s". Here, RBM-SP-BST-PP solved D=0.5 n=60 in 0.02 s (3/3).
- Paper: at D=0.5 n=60, RBM-SP-BST without PP solves only 63 % within 300 s, PP solves all (0.29 s on average), and PP needs about 30 % more actions. Here, BST without PP solved 2/3 at D=0.5 n=50 in 30 s, PP solved 6/6, and PP used about 1.4-1.9x the actions of BST (1.99 vs 1.42 x n). This is qualitatively the same, with a larger action overhead.
- Paper, D=0.3 with 20-100 cylinders: 100 % success, and actions close to the 1 x n minimum. Here: 12/12 for BST at D=0.3, with 1.02-1.10 x n actions.
- Paper, cuboids: RBM-SP-BST is efficient at D=0.3 (10-30 objects) and handles D=0.4 (50 objects in about 28.6 s, a figure quoted only in a summary, so unverified). Here: 15/15 stick instances up to D=0.4 n=20, at most 4 s each.
- The baselines (fmRS/BiRRT, MCTS) were not run.

## How to reproduce
```
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/arc-l__TRLB.git
cd arc-l__TRLB
docker build --progress=plain -t osrr/arc-l__trlb:demo .
docker run --rm --name osrr_trlb -v $PWD/out:/tmp/trlb_results osrr/arc-l__trlb:demo
# subsets / options
docker run --rm --name osrr_trlb -e DEMO_PAIRS=5 -e DEMO_TIMEOUT=60 -e DEMO_DISK_CONFIGS=0.4:50 -e DEMO_DISK_METHODS=BST osrr/arc-l__trlb:demo
docker run --rm --name osrr_trlb osrr/arc-l__trlb:demo python docker/run_benchmark.py stick --configs 0.3:30 --pairs 3 --timeout 60
```
Build log: /data/ecervera/replication_scratch/arc-l__TRLB/build.log. Run logs: demo.log (run #1, with the invalid plan), demo2.log (final run), seed{1,2,3}.log; CSVs in results/.

## Limitations / notes
- Gurobi OPT buffer generation (and everything else needing Gurobi) was not run; only SP was used. The selector does not pass `primitive_plan` to BST/ST, so TBM/RO only take effect for OS; only RBM was benchmarked.
- The upstream `run_experiments.py` scripts plan correctly but need an interactive ENTER for the animation; the headless demo uses its own driver script.
- Results are stochastic (sampling buffers and random tree expansion), and the parent seed is fixed. Small sample (3 pairs per config) and a 30 s limit instead of 300 s.
- In 1 of about 60 BST runs at D=0.5 n=50 (run #1), the upstream planner returned a plan with an overlapping placement, caught by the replay validator. It was not reproduced in 9 reruns.
- The running buffer metric counts every object parked off-goal, so with PP (which first moves objects aside) it is large, about 40-50.
- The fmRS and MCTS baselines were not benchmarked. CPU only, no GPU needed.
