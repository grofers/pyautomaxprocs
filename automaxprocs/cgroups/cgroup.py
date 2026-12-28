# -*- coding: utf-8 -*-

import os


class CGroup:
    def __init__(self, path):
        self.path = path

    def path(self):
        return self.path

    def param_path(self, param):
        return os.path.join(self.path, param)

    def read_first_line(self, param):
        file_path = self.param_path(param)
        with open(file_path, "r") as reader:
            for row in reader:
                if row:
                    return row.strip()

    def read_int(self, param):
        try:
            first_row = self.read_first_line(param)
        except FileNotFoundError:
            return 0
        try:
            return int(first_row) if first_row else 0
        except ValueError:
            return 0


class CGroupV2(CGroup):
    """Unified hierarchy CPU quota, bounded by visible ancestor limits."""

    def __init__(self, path, mount_root):
        super().__init__(path)
        self.mounts = []
        self.add_mount(path, mount_root)

    def add_mount(self, path, mount_root):
        self.mounts.append((os.path.normpath(path), os.path.normpath(mount_root)))

    def cpu_quota(self):
        limit = None
        for path, mount_root in self.mounts:
            candidate = self._mount_quota(path, mount_root)
            if candidate is not None:
                limit = candidate if limit is None else min(limit, candidate)
        return (limit, True) if limit is not None else (-1, False)

    @staticmethod
    def _mount_quota(path, mount_root):
        limit = None
        while True:
            try:
                with open(os.path.join(path, "cpu.max"), "r") as reader:
                    quota, period = reader.readline().split()
                period = int(period)
                if quota != "max" and period > 0:
                    quota = int(quota)
                    if quota > 0:
                        ratio = float(quota) / period
                        limit = ratio if limit is None else min(limit, ratio)
            except (OSError, ValueError):
                # Some ancestors (including the hierarchy root) may not
                # expose cpu.max; other visible ancestors can still limit us.
                pass
            if path == mount_root:
                break
            parent = os.path.dirname(path)
            if parent == path:
                break
            path = parent
        return limit
