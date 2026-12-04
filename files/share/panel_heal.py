#!/usr/bin/env python3
# Puts this desktop's genmon plugins (the status button, now playing) back on the panel after
# xfce4-panel dropped them from its config. The quick settings daemon watches for that; `panel-heal`
# runs one repair by hand. An empty ~/.config/desktop-look/no-panel-heal switches it off.
import os
import re
import sys

from gi.repository import Gio, GLib

CHANNEL = 'xfce4-panel'
OFF = os.path.expanduser('~/.config/desktop-look/no-panel-heal')
BIN = os.path.expanduser('~/.local/bin/')
# the plugins as xfconf/xfce4-panel.xml has them, and where each one sits on the main panel
WANTED = [
    {'cmd': 'status-icons', 'name': 'the status button', 'id': 24, 'font': 'Inter SemiBold 9.5',
     'after': 'systray', 'before': 'clock'},
    {'cmd': 'now-playing', 'name': 'now playing', 'id': 23, 'font': 'Inter 9.5', 'first': True},
]
GAP, LIMIT = 600, 3  # seconds between two repairs, and repairs per run


def call(conn, dest, path, iface, method, args):
    # never starts xfconfd: install.sh stops it on purpose while it swaps the panel layout
    return conn.call_sync(dest, path, iface, method, args, None, Gio.DBusCallFlags.NO_AUTO_START,
                          3000, None)


def running(conn, name):
    return call(conn, 'org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus',
                'NameHasOwner', GLib.Variant('(s)', (name,))).unpack()[0]


def xfconf(conn, method, args):
    return call(conn, 'org.xfce.Xfconf', '/org/xfce/Xfconf', 'org.xfce.Xfconf', method, args)


def slot(row, kinds, spec):
    for key, shift in (('after', 1), ('before', 0)):
        for n, plugin in enumerate(row):
            if spec.get(key) and kinds.get(plugin) == spec[key]:
                return n + shift
    return 0 if spec.get('first') else len(row)


def plan(props):
    """The properties to write so that every wanted plugin is on a panel again, and their names."""
    rows = {p: list(v) for p, v in props.items() if re.fullmatch(r'/panels/panel-\d+/plugin-ids', p)}
    if not rows:
        return {}, []
    kinds, cmds = {}, {}
    for p, v in props.items():
        m = re.fullmatch(r'/plugins/plugin-(\d+)(/command)?', p)
        if m and isinstance(v, str):
            (cmds if m.group(2) else kinds)[int(m.group(1))] = v
    listed = {i for row in rows.values() for i in row}
    # the main panel is the one with the tray; the panels of other monitors carry neither plugin
    main = next((p for p in sorted(rows) if any(kinds.get(i) == 'systray' for i in rows[p])),
                min(rows))
    changes, names = {}, []
    for spec in WANTED:
        own = [i for i, c in cmds.items() if c.split() and os.path.basename(c.split()[0]) == spec['cmd']]
        if any(i in listed for i in own):
            continue
        used = set(kinds) | listed
        n = own[0] if own else spec['id'] if spec['id'] not in used else max(used) + 1
        base = f'/plugins/plugin-{n}'
        changes.update({base: 'genmon', base + '/command': BIN + spec['cmd'],
                        base + '/update-period': 2000, base + '/use-label': False,
                        base + '/enable-single-row': True, base + '/font': spec['font']})
        rows[main].insert(slot(rows[main], kinds, spec), n)
        changes[main] = rows[main]
        kinds[n] = 'genmon'
        listed.add(n)
        names.append(spec['name'])
    return changes, names


def variant(value):
    if isinstance(value, bool):
        return GLib.Variant('b', value)
    if isinstance(value, int):
        return GLib.Variant('i', value)
    if isinstance(value, list):
        return GLib.Variant('av', [GLib.Variant('i', v) for v in value])
    return GLib.Variant('s', value)


def heal(conn=None):
    """Restores the missing plugins and restarts the panel. Returns their names, or a reason."""
    if os.path.exists(OFF):
        return [], 'switched off by ' + OFF
    try:
        conn = conn or Gio.bus_get_sync(Gio.BusType.SESSION, None)
        if not (running(conn, 'org.xfce.Xfconf') and running(conn, 'org.xfce.Panel')):
            return [], 'the panel is not running'
        props = xfconf(conn, 'GetAllProperties', GLib.Variant('(ss)', (CHANNEL, '/'))).unpack()[0]
        changes, names = plan(props)
        # plugins first: the panel must find them when the id list changes
        for prop in sorted(changes, key=lambda p: p.startswith('/panels/')):
            xfconf(conn, 'SetProperty', GLib.Variant('(ssv)', (CHANNEL, prop, variant(changes[prop]))))
    except GLib.Error as e:
        return [], e.message
    if names:
        try:
            Gio.Subprocess.new(['xfce4-panel', '-r'], Gio.SubprocessFlags.NONE)
        except GLib.Error as e:
            return names, e.message
    return names, ''


def sentence(names):
    one, who = len(names) == 1, ' and '.join(names)
    return (f"{who[0].upper()}{who[1:]} {'was' if one else 'were'} missing from the panel and "
            f"{'is' if one else 'are'} back in place.")


class Guard:
    """Repairs the panel at login and whenever its plugin list changes."""

    def __init__(self):
        self.last, self.count, self.pending = 0.0, 0, None
        try:
            self.conn = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        except GLib.Error:
            return
        self.conn.signal_subscribe('org.xfce.Xfconf', 'org.xfce.Xfconf', None, '/org/xfce/Xfconf',
                                   None, Gio.DBusSignalFlags.NONE, self.changed)
        self.soon(15)
        # the cooldown may have swallowed a change, so look again now and then
        GLib.timeout_add_seconds(GAP, lambda: self.soon(1) or True)

    def changed(self, _conn, _sender, _path, _iface, _signal, params):
        channel, prop = params.unpack()[:2]
        if channel == CHANNEL and prop.startswith(('/panels/', '/plugins/plugin-')):
            self.soon(5)

    def soon(self, seconds):
        if self.pending is None:
            self.pending = GLib.timeout_add_seconds(seconds, self.check)

    def check(self):
        self.pending = None
        now = GLib.get_monotonic_time() / 1e6
        if self.count >= LIMIT or (self.count and now - self.last < GAP):
            return False
        names, _ = heal(self.conn)
        if names:
            self.last, self.count = now, self.count + 1
            text = sentence(names)
            if self.count == LIMIT:
                text += ' It keeps happening, so this was the last automatic repair: run panel-heal.'
            notify(text)
        return False


def notify(text):
    try:
        Gio.Subprocess.new(['notify-send', '-a', 'Panel', '-i', 'dialog-information',
                            'Panel repaired', text], Gio.SubprocessFlags.NONE)
    except GLib.Error:
        pass


if __name__ == '__main__':
    done, why = heal()
    print(sentence(done) if done else 'Nothing to repair' + (f': {why}.' if why else '.'))
    sys.exit(0 if done or not why else 1)
