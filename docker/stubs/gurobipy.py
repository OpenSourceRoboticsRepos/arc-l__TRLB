"""Stub for gurobipy (licensed solver, not used in the replication).

The upstream code imports gurobipy at module level (buffer_allocation/Buffer_Generation.py),
even though it is only used when buffer_generation='OPT'. The replication always uses
buffer_generation='SP' (sampling), so any actual use of Gurobi raises loudly.
"""


class _GRB(object):
    CONTINUOUS = 'C'
    BINARY = 'B'
    INTEGER = 'I'
    MINIMIZE = 1
    MAXIMIZE = -1

    def __getattr__(self, name):
        return name


GRB = _GRB()


def Model(*args, **kwargs):
    raise RuntimeError("gurobipy stub: Gurobi (OPT buffer generation) is not available in this "
                       "replication; use buffer_generation='SP'")


def quicksum(*args, **kwargs):
    raise RuntimeError("gurobipy stub: Gurobi is not available")
