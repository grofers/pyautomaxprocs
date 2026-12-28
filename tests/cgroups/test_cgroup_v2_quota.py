import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from automaxprocs.cgroups.cgroups import new_cgroups
from automaxprocs.runtime.cpu_quota_linux import cpu_quota_to_max_procs
from automaxprocs.runtime.runtime import CPUQuotaUsed, CPUQuotaMinUsed, CPUQuotaUndefined


class TestCgroupV2Quota(unittest.TestCase):
    def run_case(self, root_quota, leaf_quota, expected, min_value=1):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mount = root / "cgroup"
            leaf = mount / "service"
            leaf.mkdir(parents=True)
            if root_quota is not None:
                (mount / "cpu.max").write_text(root_quota)
            if leaf_quota is not None:
                (leaf / "cpu.max").write_text(leaf_quota)
            proc = root / "proc_cgroup"
            proc.write_text("0::/service\n")
            mountinfo = root / "mountinfo"
            mountinfo.write_text("29 23 0:26 / %s rw - cgroup2 cgroup rw\n" % mount)
            with patch("automaxprocs.runtime.cpu_quota_linux.new_cgroups_for_current_process",
                       lambda: new_cgroups(str(mountinfo), str(proc))):
                self.assertEqual(cpu_quota_to_max_procs(min_value), expected)

    def test_leaf_limit(self):
        self.run_case("max 100000", "200000 100000", (2, CPUQuotaUsed))

    def test_parent_limit(self):
        self.run_case("100000 100000", "max 100000", (1, CPUQuotaUsed))

    def test_parent_more_restrictive(self):
        self.run_case("200000 100000", "500000 100000", (2, CPUQuotaUsed))

    def test_fractional_limit(self):
        self.run_case("max 100000", "50000 100000", (1, CPUQuotaMinUsed))

    def test_unlimited(self):
        self.run_case("max 100000", "max 100000", (-1, CPUQuotaUndefined))

    def test_invalid_period(self):
        self.run_case("max 100000", "50000 0", (-1, CPUQuotaUndefined))

    def test_missing_leaf_quota(self):
        self.run_case("200000 100000", None, (2, CPUQuotaUsed))

    def test_mount_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mount = root / "cgroup"
            mount.mkdir()
            (root / "cpu.max").write_text("100000 100000")
            (mount / "cpu.max").write_text("400000 100000")
            proc = root / "proc_cgroup"
            proc.write_text("0::/slice/service\n")
            mountinfo = root / "mountinfo"
            mountinfo.write_text("29 23 0:26 /slice/service %s rw - cgroup2 cgroup rw\n" % mount)
            self.assertEqual(new_cgroups(str(mountinfo), str(proc)).cpu_quota(), (4, True))

    def test_hybrid_prefers_v1_cpu(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            v1 = root / "v1"
            v2 = root / "v2"
            v1.mkdir()
            v2.mkdir()
            (v1 / "cpu.cfs_quota_us").write_text("300000")
            (v1 / "cpu.cfs_period_us").write_text("100000")
            (v1 / "cpu.shares").write_text("2048")
            (v2 / "cpu.max").write_text("100000 100000")
            proc = root / "proc_cgroup"
            proc.write_text("0::/\n2:cpu:/\n")
            mountinfo = root / "mountinfo"
            mountinfo.write_text("29 23 0:26 / %s rw - cgroup2 cgroup rw\n"
                                 "30 23 0:27 / %s rw - cgroup cgroup rw,cpu\n" % (v2, v1))
            groups = new_cgroups(str(mountinfo), str(proc))
            self.assertEqual(groups.cpu_quota(), (3, True))
            self.assertEqual(groups.cpu_request(), (2, True))

    def test_multiple_mounts_keep_visible_ancestor_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wide = root / "wide"
            narrow = root / "narrow"
            (wide / "service").mkdir(parents=True)
            narrow.mkdir()
            (wide / "cpu.max").write_text("200000 100000")
            (wide / "service" / "cpu.max").write_text("max 100000")
            (narrow / "cpu.max").write_text("max 100000")
            proc = root / "proc_cgroup"
            proc.write_text("0::/service\n")
            mountinfo = root / "mountinfo"
            mountinfo.write_text("29 23 0:26 / %s rw - cgroup2 cgroup rw\n"
                                 "30 23 0:26 /service %s rw - cgroup2 cgroup rw\n" % (wide, narrow))
            self.assertEqual(new_cgroups(str(mountinfo), str(proc)).cpu_quota(), (2, True))
