# automaxprocs

Automatically get Linux container CPU quota like uber automaxprocs.

```python
>>> from automaxprocs import maxprocs
>>> maxprocs.get_cpu_count()
4
>>> maxprocs.get_max_procs() 
2
```

On Linux, worker counts are bounded by the process CPU affinity mask as
well as the cgroup CPU quota or request. If affinity is unavailable, the
reported system CPU count is used.
