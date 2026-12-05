# TRLB (ICRA 2022, "Fast High-Quality Tabletop Rearrangement in Bounded Workspace") - headless demo.
# Pure Python, CPU only. Python 3.6 + the versions pinned in requirements.txt, except gurobipy
# (licensed; replaced by a stub, the demo uses sampling-based buffer allocation 'SP').
#
# Build: docker build --progress=plain -t osrr/arc-l__trlb:demo .
# Run:   docker run --rm --name osrr_trlb osrr/arc-l__trlb:demo
#        (disk RBM-SP-{BST,ST,OS}, disk RBM-SP-BST-PP (dense) + stick RBM-SP-BST on bundled instances, prints [demo] RESULT: PASS|FAIL)
# Options: -e DEMO_PAIRS=3 -e DEMO_TIMEOUT=30 -e DEMO_DISK_CONFIGS=0.4:10,0.4:20 \
#          -e DEMO_STICK_CONFIGS=0.3:10 -e DEMO_DISK_METHODS=BST -e DEMO_PP_CONFIGS=0.5:50
#          CSV results in /tmp/trlb_results (mount a volume to keep them).
# Upstream scripts (they open plot windows; with MPLBACKEND=Agg they run headless):
#        docker run --rm osrr/arc-l__trlb:demo python disk_experiments/run_experiments.py
FROM python:3.6-slim-bullseye

ENV PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg PIP_NO_CACHE_DIR=1
RUN pip install numpy==1.18.5 matplotlib==2.2.4 ujson==4.0.2 Shapely==1.7.1

WORKDIR /opt/TRLB
COPY . /opt/TRLB
ENV PYTHONPATH=/opt/TRLB/docker/stubs
CMD ["bash", "/opt/TRLB/docker/run_demo.sh"]
