# CLAUDE.md

## What this is
This clone is checked out at `main`, the ICRA 2022 TRLB code (it was replicated from the other clone,
/data/ecervera/OSRR/ICRA/2022/repos/arc-l__TRLB). The IROS 2023 paper "Effectively Rearranging Heterogeneous Objects on
Cluttered Tabletops" (Gao, Yu, Punjabi, Yu; arXiv 2306.14240) is on the remote branch **`heteTORO`** (commit
268fb50). The checkout is **not** switched: the Dockerfile downloads that commit from GitHub. Everything below
describes the `heteTORO` code (`hetrogenous_objects/`), which is pure Python (numpy, shapely, matplotlib, ujson, pandas,
opencv for polygon areas, wrapt_timeout_decorator; pybullet is used only for animations and YCB model generation).

Problem (HeTORI): move n heterogeneous objects (cuboids, ellipses ('disc'), general polygons) from start to goal poses
in a 1000x1000 workspace with pick-n-place actions. There are two objectives: PP (number of actions) and TI (task
impedance: the sum of per-object costs f(I_i) over the actions; in the code these are area-based weights, `flag='effort'`).

## Layout (branch heteTORO, `hetrogenous_objects/`)
- `TRLB/`: TRLB (bidirectional search tree + lazy buffer sampling); `primitive_plan='TBM'` (total buffer, FVS DP) or `'RBM'`
  (running buffer, DFS-DP). `Bi_Directional_Search_Tree_Planner(start, goal, H, W, Density, primitive_plan=...)`.
- `Vertex_Weighted_TRLB/`: ETBM / ERBM, the same planner with weighted TBM/RBM (the weights are pose element [6]).
- `Python_MCTS/`: MCTS (`Py_MCTS(start, goal, 0, W, H, heuristic, UCB_scalar, collision_check, ...)`); heuristic 0 is
  plain UCB and heuristic 2 adds the weight to the exploration term (EMCTS for PP); collision_check `'bv'` is the
  bounding disc broad phase plus polygon narrow phase.
- `Modified_Rewards_Python_MCTS/`: MCTS whose reward is the sum of weights at goal (EMCTS for TI).
- `tools/util.py`: `get_arrangements(n, label, D, instances_choice, flag)` loads `instances/<label>/Density=x/numObjs=n/<id>_n_D.json`
  and appends weights: `flag='coll'` gives the HeCP collision probability heuristic, `flag='effort'` gives area (TI).
- `instances/`: `random_general` = paper RAND scenario (cuboids + ellipses), `Klotski_blocks_2large` = SQ scenario
  (2 large squares, 9:1 area), and others (YCB, Tetris, discs, sticks). 50 instances per (D, n).
- `run_experiments.py` (`batch_run_tests` -> `experiment_recorders.py`, 600 s timeout via wrapt_timeout_decorator, CSVs in
  `results/`); `run_demo.py` (a YCB example + matplotlib and pybullet animation, interactive).
- Planners return `planner.action_list = [(obj_id, from_pose, to_pose), ...]`.

## Docker (replication)
- `Dockerfile`: python:3.8-slim-bullseye, deps pinned from the branch's requirements.txt (+ pandas 1.1.5,
  opencv-python-headless 4.5.5.64, wrapt_timeout_decorator), downloads the heteTORO tarball at 268fb50 to /opt/TRLB.
  The build context is only `docker/` (`.dockerignore`).
- `docker/run_hete_benchmark.py`: a headless benchmark. It takes scenarios `RAND|SQ:density:n:PP|TI` and methods
  TBM,ETBM,RBM,ERBM,MCTS,EMCTS, runs each instance in a forked child with a timeout (default 3 in parallel), replays and
  validates each plan with shapely (pick matches pose, inside workspace, no overlap, all at goal), and writes a CSV to /tmp/hete_results.
- `docker/run_demo.sh` (default CMD): PP on RAND and SQ (rho=0.3, n=20, 6 methods) + TI on RAND (rho=0.3, n=20),
  3 instances each, 120 s; prints `[demo] RESULT: PASS|FAIL`.

The image tag is `osrr/arc-l__trlb:demo-iros2023`, because `osrr/arc-l__trlb:demo` is the ICRA 2022 image.
```
docker build --progress=plain -t osrr/arc-l__trlb:demo-iros2023 .
docker run --rm --name osrr_trlb_hete osrr/arc-l__trlb:demo-iros2023
docker run --rm osrr/arc-l__trlb:demo-iros2023 python /opt/docker/run_hete_benchmark.py --scenario RAND:0.4:20:PP --instances 3 --timeout 180
```
