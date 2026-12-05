#!/usr/bin/env bash
# Headless TRLB demo: disk (cylindrical) and stick (cuboid) benchmarks on bundled instances.
# Env: DEMO_PAIRS [3] instance pairs per config, DEMO_TIMEOUT [30] s per instance,
#      DEMO_DISK_CONFIGS, DEMO_PP_CONFIGS, DEMO_STICK_CONFIGS (density:n,...), DEMO_DISK_METHODS [BST,ST,OS]
set -u
cd /opt/TRLB
PAIRS="${DEMO_PAIRS:-3}"; TO="${DEMO_TIMEOUT:-30}"
DISK_CFG="${DEMO_DISK_CONFIGS:-0.3:20,0.4:20,0.4:50,0.5:50,0.3:100,0.4:100}"
STICK_CFG="${DEMO_STICK_CONFIGS:-0.2:10,0.2:20,0.3:10,0.3:20,0.4:20}"
METHODS="${DEMO_DISK_METHODS:-BST,ST,OS}"
echo "[demo] === Disk (cylindrical) instances: RBM-SP-{${METHODS}} ==="
python docker/run_benchmark.py disk --configs "$DISK_CFG" --pairs "$PAIRS" --methods "$METHODS" --timeout "$TO"; r1=$?
PP_CFG="${DEMO_PP_CONFIGS:-0.5:50,0.5:60}"
echo "[demo] === Disk (cylindrical) dense instances with preprocessing: RBM-SP-BST-PP ==="
python docker/run_benchmark.py disk --configs "$PP_CFG" --pairs "$PAIRS" --methods BST --pp --timeout "$TO" --out /tmp/trlb_results/pp; r3=$?
echo "[demo] === Stick (cuboid) instances: RBM-SP-BST ==="
python docker/run_benchmark.py stick --configs "$STICK_CFG" --pairs "$PAIRS" --timeout "$TO"; r2=$?
if [[ $r1 -eq 0 && $r2 -eq 0 && $r3 -eq 0 ]]; then echo "[demo] RESULT: PASS"; exit 0; else echo "[demo] RESULT: FAIL (disk=$r1 disk_pp=$r3 stick=$r2)"; exit 1; fi
