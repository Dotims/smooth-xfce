# The on-screen display: a glass label low in the middle of the screen for the volume, the output
# the sound moved to, workspace names, "Copied" and a picked colour. It lives in the quick settings
# daemon, which keeps the window ready; `osd`, `volume` and `pick-color` reach it over D-Bus.
import math
import re

import cairo
from popup import label  # first: it picks the GTK version
from status_bar import rounded
from gi.repository import Gdk, GLib, Gtk

CSS = b"""
#osd {
  background-color: rgba(22, 22, 30, 0.88); border: 1px solid rgba(255, 255, 255, 0.10);
  border-radius: 16px; padding: 14px 26px; min-height: 34px;
}
#osd .osd-text { font-size: 17pt; font-weight: 600; }
#osd .osd-glyph { font-family: "JetBrainsMono Nerd Font Propo"; font-size: 19pt; }
#osd .osd-value { font-size: 13pt; font-weight: 600; font-feature-settings: "tnum"; }
#osd.muted .osd-glyph, #osd.muted .osd-value { color: #565f89; }
"""
BLUE, GREY = (0x7a / 255, 0xa2 / 255, 0xf7 / 255), (0x56 / 255, 0x5f / 255, 0x89 / 255)
GLYPHS = {'headphones': '\U000f02cb', 'display': '\U000f0379', 'speaker': '\U000f04c3',
          'muted': '\U000f075f', 'mic': '\U000f036c', 'mic-off': '\U000f036d'}
LEVELS = ('\U000f057f', '\U000f0580', '\U000f057e')  # low, medium, high


def volume_glyph(kind, percent, muted):
    # headphones and a display say where the sound goes; a speaker shows how loud it is
    if muted or percent == 0:
        return GLYPHS['muted']
    return GLYPHS.get(kind) if kind != 'speaker' else LEVELS[(percent >= 34) + (percent >= 67)]


class Bar(Gtk.DrawingArea):
    """The level as a thin bar that eases to each new value."""

    def __init__(self):
        super().__init__(valign=Gtk.Align.CENTER)
        self.set_size_request(210, 6)
        self.shown = self.target = 0.0
        self.muted = False
        self.ticking = False
        self.before = None
        self.connect('draw', self.draw)

    def set(self, percent, muted, start=None):
        self.target, self.muted = min(max(percent, 0), 100) / 100, muted
        if start is not None:
            self.shown = min(max(start, 0), 100) / 100
        if self.shown != self.target and not self.ticking:
            self.ticking, self.before = True, None
            self.add_tick_callback(self.step)
        self.queue_draw()

    def step(self, _widget, clock):
        now = clock.get_frame_time() / 1e6
        dt = min(now - self.before, 0.05) if self.before else 1 / 120
        self.before = now
        self.shown += (self.target - self.shown) * (1 - math.exp(-dt / 0.04))
        if abs(self.target - self.shown) < 0.002:
            self.shown, self.ticking = self.target, False
        self.queue_draw()
        return self.ticking

    def draw(self, _widget, cr):
        w, h = self.get_allocated_width(), self.get_allocated_height()
        rounded(cr, 0, 0, w, h, h / 2)
        cr.set_source_rgba(1, 1, 1, 0.10)
        cr.fill_preserve()
        cr.clip()
        cr.rectangle(0, 0, w * self.shown, h)
        cr.set_source_rgb(*(GREY if self.muted else BLUE))
        cr.fill()


class Swatch(Gtk.DrawingArea):
    """A picked colour as a small rounded square."""

    def __init__(self):
        super().__init__(valign=Gtk.Align.CENTER)
        self.set_size_request(22, 22)
        self.rgb = (0, 0, 0)
        self.connect('draw', self.draw)

    def draw(self, _widget, cr):
        w, h = self.get_allocated_width(), self.get_allocated_height()
        rounded(cr, 0.5, 0.5, w - 1, h - 1, 6)
        cr.set_source_rgb(*self.rgb)
        cr.fill_preserve()
        # the edge keeps a colour close to the glass visible
        cr.set_source_rgba(1, 1, 1, 0.22)
        cr.set_line_width(1)
        cr.stroke()


class Osd:
    def __init__(self):
        css = Gtk.CssProvider()
        css.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
        w = self.win = Gtk.Window(type=Gtk.WindowType.POPUP)
        w.set_type_hint(Gdk.WindowTypeHint.NOTIFICATION)
        w.set_role('osd')  # picom's rule goes by the role
        w.set_visual(w.get_screen().get_rgba_visual())
        w.set_app_paintable(True)
        # clicks go through to whatever is underneath
        w.connect('realize', lambda win: win.input_shape_combine_region(cairo.Region()))
        self.box = Gtk.Box(spacing=14)
        self.box.set_name('osd')
        self.glyph, self.swatch = label('osd-glyph'), Swatch()
        self.text = label('osd-text', ellipsize=3, max_width_chars=32)
        self.bar, self.value = Bar(), label('osd-value', xalign=1, width_chars=3)
        for child in (self.glyph, self.swatch, self.text, self.bar, self.value):
            child.set_no_show_all(True)
            self.box.pack_start(child, False, False, 0)
        w.add(self.box)
        self.box.show()
        self.timer = None

    def level(self, glyph, percent, muted, before=None):
        """The volume: a glyph, the bar and the number. The bar starts at `before` when it opens."""
        start = before if not self.bar.get_visible() or not self.win.get_visible() else None
        self.bar.set(percent, muted, start)
        self.value.set_text(str(percent))
        self.show(glyph, None, True, muted, 1400)

    def label(self, text, glyph=None, dim=False):
        self.text.set_text(text)
        # a word reads in under a second, a line of text takes longer
        self.show(glyph, text, False, dim, min(900 + 30 * max(len(text) - 12, 0), 2000))

    def color(self, text):
        """A colour as #rrggbb: the colour itself next to its name."""
        if not re.fullmatch(r'#[0-9a-fA-F]{6}', text):
            return self.label(text)
        self.swatch.rgb = tuple(int(text[i:i + 2], 16) / 255 for i in (1, 3, 5))
        self.swatch.queue_draw()
        self.text.set_text(text)
        self.show(None, text, False, False, 1600, swatch=True)

    def show(self, glyph, text, level, dim, ms, swatch=False):
        self.glyph.set_text(glyph or '')
        self.glyph.set_visible(bool(glyph))
        self.swatch.set_visible(swatch)
        self.text.set_visible(text is not None)
        self.bar.set_visible(level)
        self.value.set_visible(level)
        ctx = self.box.get_style_context()
        (ctx.add_class if dim else ctx.remove_class)('muted')
        _, size = self.win.get_preferred_size()  # the natural size: the minimum ellipsizes the text
        self.win.resize(size.width, size.height)
        display = Gdk.Display.get_default()
        geo = (display.get_primary_monitor() or display.get_monitor(0)).get_geometry()
        self.win.move(geo.x + (geo.width - size.width) // 2, geo.y + int(geo.height * 0.78))
        self.win.show()
        if self.timer is not None:
            GLib.source_remove(self.timer)
        self.timer = GLib.timeout_add(ms, self.hide)

    def hide(self):
        self.timer = None
        self.win.hide()
        return False
