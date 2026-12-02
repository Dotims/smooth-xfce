# Draws the panel status button (Wi-Fi, Bluetooth, volume, battery) as one image for genmon.
# Runs inside the quick settings daemon; `status-icons` only prints the latest file.
import math
import os

import cairo
import gi
gi.require_version('Rsvg', '2.0'); gi.require_version('Pango', '1.0'); gi.require_version('PangoCairo', '1.0')
from gi.repository import Gio, GLib, Pango, PangoCairo, Rsvg

OUT = os.path.join(os.environ.get('XDG_RUNTIME_DIR', '/tmp'), 'status-icons')
# Adwaita's filled, rounded symbolic icons stay soft at 16 px; Qogir's thin outlines look jagged
ICONS = ['/usr/share/icons/Adwaita/symbolic/status', '/usr/share/icons/Adwaita/symbolic/devices',
         os.path.expanduser('~/.icons/Qogir-Dark/symbolic/status')]
HEIGHT, ICON, GAP, BW, BH, TGAP = 24, 16, 13, 31, 17, 5
WHITE = (0.91, 0.93, 0.98)
RED = (0xf7 / 255, 0x76 / 255, 0x8e / 255)
GREEN = (0x9e / 255, 0xce / 255, 0x6a / 255)
NAVY = (0x10 / 255, 0x11 / 255, 0x18 / 255)
BAT = '/sys/class/power_supply/BAT0'
PSU = '/sys/class/power_supply'
NET = '/sys/class/net'


def rounded(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def wired_up():
    # physical ethernet only: virtual links (docker, bridges) have no device
    for d in os.listdir(NET):
        if os.path.exists(f'{NET}/{d}/device') and not os.path.exists(f'{NET}/{d}/wireless'):
            try:
                if open(f'{NET}/{d}/operstate').read().strip() == 'up':
                    return True
            except OSError:
                pass
    return False


def icon_path(name):
    for d in ICONS:
        p = os.path.join(d, name + '.svg')
        if os.path.exists(p):
            return p


class StatusBar:
    def __init__(self):
        os.makedirs(OUT, exist_ok=True)
        self.state = {}
        self.last = None
        self.cache = {}
        self.volume = (50, False)
        self.bt = False
        self.poll()
        GLib.timeout_add_seconds(2, self.poll)
        GLib.timeout_add_seconds(6, self.poll_bt)
        self.poll_bt()

    # --- state -------------------------------------------------------------------------------

    def run(self, args, done):
        try:
            proc = Gio.Subprocess.new(args, Gio.SubprocessFlags.STDOUT_PIPE
                                      | Gio.SubprocessFlags.STDERR_SILENCE)
        except GLib.Error:
            return

        def finish(p, res):
            try:
                _, out, _ = p.communicate_utf8_finish(res)
            except GLib.Error:
                out = ''
            done(out or '')
        proc.communicate_utf8_async(None, None, finish)

    def poll(self):
        self.run(['sh', '-c', 'pactl get-sink-volume @DEFAULT_SINK@; pactl get-sink-mute @DEFAULT_SINK@'],
                 self.got_volume)
        return True

    def got_volume(self, out):
        pct = next((int(w.rstrip('%')) for w in out.split() if w.endswith('%')), 0)
        self.volume = (pct, 'Mute: yes' in out)
        self.update()

    def poll_bt(self):
        self.run(['bluetoothctl', 'devices', 'Connected'],
                 lambda out: (setattr(self, 'bt', 'Device ' in out), self.update()))
        return True

    def wifi(self):
        try:
            for line in open('/proc/net/wireless').read().splitlines()[2:]:
                return int(float(line.split()[2]))
        except (OSError, ValueError, IndexError):
            pass
        return None

    def battery(self):
        try:
            level, status = int(open(f'{BAT}/capacity').read()), open(f'{BAT}/status').read().strip()
        except (OSError, ValueError):
            return None
        # plugged in also covers 'Not charging' and 'Full', when a charge threshold holds the level
        return level, status, status == 'Charging' or self.on_mains()

    def on_mains(self):
        for d in os.listdir(PSU):
            try:
                if (open(f'{PSU}/{d}/type').read().strip() == 'Mains'
                        and open(f'{PSU}/{d}/online').read().strip() == '1'):
                    return True
            except OSError:
                pass
        return False

    # --- drawing -------------------------------------------------------------------------------

    def update(self):
        q = self.wifi()
        if q is None and wired_up():
            wifi = 'network-wired-symbolic'
        elif q is None:
            wifi = 'network-wireless-offline-symbolic'
        else:
            wifi = 'network-wireless-signal-' + ('excellent' if q >= 55 else 'good' if q >= 40
                                                 else 'ok' if q >= 25 else 'weak') + '-symbolic'
        vol, muted = self.volume
        sound = 'audio-volume-' + ('muted' if muted or vol == 0 else 'high' if vol >= 67
                                   else 'medium' if vol >= 34 else 'low') + '-symbolic'
        state = (wifi, self.bt, sound, self.battery())
        if state == self.last:
            return
        self.last = state
        self.render(*state)
        tip = [f'Volume {vol}%' + (' (muted)' if muted else '')]
        if state[3]:
            level, status, plugged = state[3]
            tip.append(f'battery {level}%' + (', charging' if status == 'Charging'
                                               else ', plugged in' if plugged else ''))
        self.write('tooltip', ' · '.join(tip).encode())

    def svg(self, name):
        if name not in self.cache:
            path = icon_path(name)
            self.cache[name] = Rsvg.Handle.new_from_file(path) if path else None
        return self.cache[name]

    def render(self, wifi, bt, sound, battery):
        items = [wifi] + (['bluetooth-active-symbolic'] if bt else []) + [sound]
        width = len(items) * ICON + (len(items) - 1) * GAP
        if battery:
            width += GAP + self.percent(battery[0])[1] + TGAP + BW + 3
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, HEIGHT)
        cr = cairo.Context(surf)
        x = 0
        for name in items:
            self.draw_icon(cr, name, x, (HEIGHT - ICON) / 2)
            x += ICON + GAP
        if battery:
            self.draw_battery(cr, x, HEIGHT / 2, *battery)
        tmp = os.path.join(OUT, 'icons.png.tmp')
        surf.write_to_png(tmp)
        os.replace(tmp, os.path.join(OUT, 'icons.png'))

    def draw_icon(self, cr, name, x, y):
        handle = self.svg(name)
        if not handle:
            return
        # render the symbolic icon as a mask and paint it in one colour
        mask = cairo.ImageSurface(cairo.FORMAT_ARGB32, ICON, ICON)
        mcr = cairo.Context(mask)
        rect = Rsvg.Rectangle()
        rect.x, rect.y, rect.width, rect.height = 0, 0, ICON, ICON
        handle.render_document(mcr, rect)
        cr.set_source_rgb(*WHITE)
        cr.mask_surface(mask, x, y)

    def percent(self, level):
        # the percentage as a layout and its width; it sits left of the battery in the icons' white
        if not hasattr(self, 'text_cr'):
            self.text_cr = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
        layout = PangoCairo.create_layout(self.text_cr)
        fo = cairo.FontOptions()
        fo.set_antialias(cairo.ANTIALIAS_GRAY)  # subpixel colour fringes show on a transparent image
        PangoCairo.context_set_font_options(layout.get_context(), fo)
        layout.context_changed()
        desc = Pango.FontDescription('Inter Bold')
        desc.set_absolute_size(14 * Pango.SCALE)
        layout.set_font_description(desc)
        layout.set_text(f'{level}%', -1)
        return layout, layout.get_pixel_size()[0]

    def draw_battery(self, cr, x, cy, level, status, plugged):
        # macOS style: the percentage, then an outlined battery whose fill shows the level and a
        # bolt inside it while the charger is in (green while it charges)
        layout, tw = self.percent(level)
        th = layout.get_pixel_size()[1]
        cr.set_source_rgb(*WHITE)
        cr.move_to(x, round(cy - th / 2))
        PangoCairo.show_layout(cr, layout)
        x += tw + TGAP
        y = round(cy - BH / 2)
        rounded(cr, x + 0.75, y + 0.75, BW - 1.5, BH - 1.5, 4.5)
        cr.set_line_width(1.5)
        cr.set_source_rgba(*WHITE, 0.85)
        cr.stroke()
        cr.arc(x + BW + 0.5, cy, 2.5, -math.pi / 2, math.pi / 2)
        cr.fill()
        charging = status == 'Charging'
        fill = GREEN if charging else RED if level <= 20 else WHITE
        inner = BW - 6
        w = max(inner * min(level, 100) / 100, 2.5)
        cr.save()
        rounded(cr, x + 3, y + 3, inner, BH - 6, 2)
        cr.clip()
        rounded(cr, x + 3, y + 3, w, BH - 6, 2)
        cr.set_source_rgb(*fill)
        cr.fill()
        cr.restore()
        if plugged:
            self.draw_bolt(cr, x + BW / 2, cy)

    def draw_bolt(self, cr, cx, cy):
        # white bolt with a navy rim, so it stands out on the fill and on the empty part alike
        pts = [(1.6, -7.2), (-3.9, 1), (-0.4, 1), (-1.6, 7.2), (3.9, -1), (0.4, -1)]
        cr.move_to(cx + pts[0][0], cy + pts[0][1])
        for px, py in pts[1:]:
            cr.line_to(cx + px, cy + py)
        cr.close_path()
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.set_line_width(2)
        cr.set_source_rgb(*NAVY)
        cr.stroke_preserve()
        cr.set_source_rgb(*WHITE)
        cr.fill()

    def write(self, name, data):
        tmp = os.path.join(OUT, name + '.tmp')
        with open(tmp, 'wb') as f:
            f.write(data)
        os.replace(tmp, os.path.join(OUT, name))
