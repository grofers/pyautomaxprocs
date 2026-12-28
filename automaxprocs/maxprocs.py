# -*- coding: utf-8 -*-

import multiprocessing
import os
from automaxprocs.runtime import cpu_quota_to_max_procs, cpu_request_to_max_procs


def get_cpu_count():
    # The host CPU count may exceed the CPUs available to this process.
    try:
        return len(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        return multiprocessing.cpu_count()

def get_max_procs_request():
    max_procs, status = cpu_request_to_max_procs(1)
    if max_procs == -1:
        return get_cpu_count()
    return min(max_procs, get_cpu_count())

def get_max_procs():
    max_procs, status = cpu_quota_to_max_procs(1)
    if max_procs == -1:
        return get_cpu_count()
    return min(max_procs, get_cpu_count())
