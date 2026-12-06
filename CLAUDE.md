# CLAUDE.md

## What this is
TRLB (Tabletop Rearrangement with Lazy Buffer allocation), code for the ICRA 2022 paper
"Fast High-Quality Tabletop Rearrangement in Bounded Workspace" (Gao, Lau, Huang, Bekris, Yu).
The `main` branch is the ICRA 2022 code (branch `heteTORO` is the IROS 2023 follow-up; do not switch).
It is pure Python (numpy, shapely, matplotlib, ujson). It plans pick-and-place sequences that move
n objects from a start arrangement to a goal arrangement in a bounded square workspace (1000x1000),
using in-workspace buffer locations that are allocated lazily.

## Layout
- `disk_experiments/`: cylindrical (disk) objects.
  - `planner.py`: `TRLB_components_selector(start, goal, H, W, radius, high_level, primitive_plan, buffer_generation, robust_sampling, PP)`.
    high level `BST` (bidirectional search tree), `ST` (forward search tree) or `OS` (one shot); primitive plan `RBM`
    (running buffer min.), `TBM`, `RO`; buffer generation `SP` (sampling) or `OPT` (Gurobi); `PP` preprocessing.
    Note: the selector does not forward `primitive_plan` to BST/ST (they always use RB).
  - `primitive_plan/` (DFS-DP for running buffer, FVS DP), `local_planner/`, `buffer_allocation/` (`Buffer_Sampling.py`;
    `Buffer_Generation.py` imports `gurobipy` at module level), `high_level_planners/`, `fmrs/` (BiRRT(fmRS) baseline),
    `tools/` (instance loading `generate_instance(n, D, [id_start, id_goal])`, plotting, animation).
  - `arrangements/D=<density>/n=<n>/<id>_<n>_<D>.json`: 20 bundled instances per (D, n).
- `stick_experiments/`: cuboid objects; only RBM-SP-BST (`TRLB/Bi_Directional_Search_Tree_Optimization_Planner.py`)
  and the fmRS baseline. Instances in `arrangements/` (D = 0.2, 0.3, 0.4).
- `run_experiments.py` in each folder: one example, then opens matplotlib windows (arrangement + animation).
- Planners return `planner.action_list = [(obj_id, from_pose, to_pose), ...]`.

## Build / run (native)
Python 3.6; `pip install numpy==1.18.5 matplotlib==2.2.4 ujson==4.0.2 Shapely==1.7.1`.
`setup.py` uses `pip._internal` and requires `gurobipy==9.1.2` (licensed); avoid it, use PYTHONPATH instead.
`python disk_experiments/run_experiments.py`, `python stick_experiments/run_experiments.py` (run from the repo root;
the disk script needs `disk_experiments` on `sys.path`, e.g. `cd disk_experiments`).

## Docker (replication)
- `Dockerfile` (python:3.6-slim-bullseye, pinned deps, `docker/stubs/gurobipy.py` stub on PYTHONPATH so the
  module-level import works; any OPT call raises).
- `docker/run_benchmark.py {disk|stick}`: headless batch over bundled instance pairs (2k, 2k+1), per-instance
  timeout (SIGALRM), validates each plan by replay (picks match, no overlaps, in workspace, goal reached), reports
  actions, buffer moves, running buffer, time; CSV to /tmp/trlb_results.
- `docker/run_demo.sh`: default CMD; disk RBM-SP-{BST,ST,OS} + stick RBM-SP-BST; prints `[demo] RESULT: PASS|FAIL`.

```
docker build --progress=plain -t osrr/arc-l__trlb:demo .
docker run --rm --name osrr_trlb osrr/arc-l__trlb:demo
```

<!-- osrr-prebuilt-image -->
- Prebuilt image (instead of building): the fork's GitHub Actions workflow (`.github/workflows/osrr-docker.yml`)
  builds this Dockerfile on every push to `osrr-replication` and publishes it as a public package (linux/amd64):
  `docker pull ghcr.io/opensourceroboticsrepos/arc-l__trlb:demo`
  `docker tag ghcr.io/opensourceroboticsrepos/arc-l__trlb:demo osrr/arc-l__trlb:demo`
  then use the same `docker run` command as above. The demo itself still runs locally (data/GPU as noted above).
