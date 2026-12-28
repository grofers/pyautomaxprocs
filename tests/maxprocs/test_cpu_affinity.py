import os

import pytest

from automaxprocs import maxprocs


@pytest.mark.parametrize("function,quota_function", [
    (maxprocs.get_max_procs, "cpu_quota_to_max_procs"),
    (maxprocs.get_max_procs_request, "cpu_request_to_max_procs"),
])
@pytest.mark.parametrize("quota,expected", [(-1, 2), (8, 2), (1, 1)])
def test_worker_count_respects_affinity(monkeypatch, function, quota_function, quota, expected):
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {3, 7}, raising=False)
    monkeypatch.setattr(maxprocs.multiprocessing, "cpu_count", lambda: 64)
    monkeypatch.setattr(maxprocs, quota_function, lambda _: (quota, 0))
    assert function() == expected


@pytest.mark.parametrize("affinity_unavailable", [True, False])
def test_cpu_count_falls_back_without_affinity(monkeypatch, affinity_unavailable):
    if affinity_unavailable:
        monkeypatch.delattr(os, "sched_getaffinity", raising=False)
    else:
        def unsupported(pid):
            raise OSError("affinity not supported")
        monkeypatch.setattr(os, "sched_getaffinity", unsupported, raising=False)
    monkeypatch.setattr(maxprocs.multiprocessing, "cpu_count", lambda: 64)
    assert maxprocs.get_cpu_count() == 64


@pytest.mark.skipif(not hasattr(os, "sched_setaffinity"), reason="Linux affinity required")
def test_cpu_count_with_real_process_affinity():
    original = os.sched_getaffinity(0)
    if len(original) < 2:
        pytest.skip("requires at least two allowed CPUs")
    try:
        os.sched_setaffinity(0, {min(original)})
        assert maxprocs.get_cpu_count() == 1
    finally:
        os.sched_setaffinity(0, original)
