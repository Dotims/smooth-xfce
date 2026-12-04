# Watches what makes a desktop fall over without a word: memory, /tmp and the disks. Warns once per
# incident, names the biggest users, and tells the status button to show a mark meanwhile.
import os
import re

from popup import sh
from gi.repository import GLib

EVERY = 10  # seconds between two looks
# path, warn from this share of it used, all clear below this one
WATCH = (('/tmp', 85, 75), ('/', 95, 92), (os.path.expanduser('~'), 95, 92))
# share of the last 10 s in which tasks waited for memory: warn from, all clear below
STALL, CALM = 20.0, 5.0
GB = 1024 ** 3


def mount_of(path):
    path = os.path.realpath(path)
    while not os.path.ismount(path):
        path = os.path.dirname(path)
    return path


def in_memory(mount):
    try:
        return any(line.split()[1:3] == [mount, 'tmpfs'] for line in open('/proc/mounts'))
    except OSError:
        return False


def largest(sizes, count=3):
    top = sorted(sizes.items(), key=lambda kv: -kv[1])[:count]
    return ', '.join(f'{name} {size / GB:.1f} GB' for name, size in top if size >= 0.05 * GB)


class Resources:
    def __init__(self, on_change):
        self.on_change = on_change
        self.active = {}  # incident: one line for the status button's tooltip
        self.stalled = self.calm = 0
        GLib.timeout_add_seconds(EVERY, self.poll)

    def poll(self):
        before = dict(self.active)
        self.space()
        self.memory()
        if self.active != before:
            self.on_change(list(self.active.values()))
        return True

    # --- disks -------------------------------------------------------------------------------

    def space(self):
        seen = set()
        for path, high, low in WATCH:
            try:
                mount = mount_of(path)
                st = os.statvfs(mount)
            except OSError:
                continue
            total = st.f_blocks - st.f_bfree + st.f_bavail
            # /tmp counts only as a filesystem of its own; on the disk it is part of `/`
            if mount in seen or (path == '/tmp' and mount != path) or not total:
                continue
            seen.add(mount)
            used = 100 * (st.f_blocks - st.f_bfree) / total
            key = 'space:' + mount
            if used >= high and key not in self.active:
                title = ('' if mount == '/tmp' else 'Disk ') + f'{mount} is {used:.0f}% full'
                self.active[key] = title
                self.warn_space(mount, title, st.f_bavail * st.f_frsize, total * st.f_frsize)
            elif used < low:
                self.active.pop(key, None)

    def warn_space(self, mount, title, free, total):
        body = f'{free / GB:.1f} GB of {total / GB:.1f} GB left.'
        if not in_memory(mount):
            return notify(title, body)
        body += ' It is kept in memory, and apps fail once it is full.'

        def listed(out):
            sizes = {}
            for line in out.splitlines():
                size, _, path = line.partition('\t')
                if size.isdigit() and path != mount:
                    sizes[os.path.basename(path)] = int(size) * 1024
            top = largest(sizes)
            notify(title, body + (f'\nLargest: {top}' if top else ''))
        sh(['du', '-x', '-k', '-d', '1', mount], listed)

    # --- memory ------------------------------------------------------------------------------

    def memory(self):
        try:
            info = dict(re.findall(r'^(\w+):\s+(\d+)', open('/proc/meminfo').read(), re.M))
            total, free = int(info['MemTotal']) * 1024, int(info['MemAvailable']) * 1024
            swap, swap_free = int(info['SwapTotal']) * 1024, int(info['SwapFree']) * 1024
        except (OSError, KeyError, ValueError):
            return
        try:
            pressure = open('/proc/pressure/memory').read()
            stall = float(re.search(r'some avg10=([\d.]+)', pressure).group(1))
        except (OSError, AttributeError, ValueError):
            stall = 0.0  # a kernel without pressure information
        out = free < 0.05 * total and swap_free <= 0.10 * swap
        self.stalled = self.stalled + 1 if stall >= STALL else 0
        self.calm = self.calm + 1 if stall < CALM and not out else 0
        key = 'memory'
        # one stalled reading can be a single big allocation; two in a row is a shortage
        if (out or self.stalled >= 2) and key not in self.active:
            self.active[key] = 'Memory is running out'
            body = f'{free / GB:.1f} GB of {total / GB:.1f} GB available'
            if swap:
                body += f', {100 * (swap - swap_free) / swap:.0f}% of swap used'
            self.warn_memory(body + '.')
        elif self.calm >= 60 // EVERY:
            self.active.pop(key, None)

    def warn_memory(self, body):
        def listed(out):
            sizes = {}
            for line in out.splitlines():
                size, _, name = line.strip().partition(' ')
                if size.isdigit():
                    sizes[name.strip()] = sizes.get(name.strip(), 0) + int(size) * 1024
            top = largest(sizes)
            notify('Memory is running out', body + (f'\nLargest: {top}' if top else ''))
        sh(['ps', '-eo', 'rss=,comm='], listed)


def notify(title, body):
    # critical: it stays until dismissed and gets through Do Not Disturb
    sh(['notify-send', '-a', 'System', '-u', 'critical', '-i', 'dialog-warning', title, body])
