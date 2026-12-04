# Shared base of the panel popups (calendar, quick settings): a glass card above the panel that
# stays running hidden, toggles over D-Bus and closes on Esc or a click outside.
import subprocess
import sys

import gi
gi.require_version('Gtk', '3.0'); gi.require_version('Gdk', '3.0')
from gi.repository import Gdk, Gio, GLib, Gtk

BASE_CSS = b"""
window { background-color: transparent; }
.card {
  background-color: rgba(26, 27, 38, 0.88);
  border: 1px solid rgba(255, 255, 255, 0.10);
  border-radius: 12px;
  padding: 16px 18px 14px;
}
label { font-family: Inter; color: #c0caf5; }
"""


class Popup(Gtk.Application):
    APP_ID = ''
    CSS = b''

    def __init__(self, hidden):
        super().__init__(application_id=self.APP_ID)
        self.hidden = hidden
        self.win = None
        self.anchor = None

    # subclasses fill the card and refresh it before every open
    def build(self, card):
        raise NotImplementedError

    def refresh(self):
        pass

    def on_key(self, key):
        return False

    def on_scroll(self, ev):
        return False

    def do_startup(self):
        Gtk.Application.do_startup(self)
        self.hold()
        css = Gtk.CssProvider()
        css.load_from_data(BASE_CSS + self.CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
        w = self.win = Gtk.Window(type=Gtk.WindowType.POPUP)
        w.set_type_hint(Gdk.WindowTypeHint.POPUP_MENU)
        w.set_visual(w.get_screen().get_rgba_visual())
        w.set_app_paintable(True)
        w.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.SCROLL_MASK
                     | Gdk.EventMask.SMOOTH_SCROLL_MASK | Gdk.EventMask.KEY_PRESS_MASK)
        w.connect('button-press-event', self._press)
        w.connect('key-press-event', self._key)
        w.connect('scroll-event', lambda _w, ev: self.on_scroll(ev))
        w.connect('grab-broken-event', lambda *_: self.close())
        w.connect('size-allocate', lambda _w, a: self._pin(a.width, a.height))
        self.add_window(w)
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.get_style_context().add_class('card')
        w.add(card)
        self.build(card)
        card.show_all()

    def do_activate(self):
        if self.hidden:
            self.hidden = False
        elif self.win.get_visible():
            self.close()
        else:
            self.open()

    def open(self):
        self.refresh()
        self.place()
        self.win.show()
        GLib.timeout_add(30, self._grab, 10)

    def place(self):
        # above the clicked panel item, kept inside the screen; while open only the size is refitted
        w = self.win
        w.resize(1, 1)
        if w.get_visible():
            return
        display = Gdk.Display.get_default()
        _, px, py = display.get_default_seat().get_pointer().get_position()
        self.anchor = (px, work_area(display, display.get_monitor_at_point(px, py)))
        size, _ = w.get_preferred_size()  # resize(1, 1) leaves the window at its minimum size
        w.move(*self._spot(size.width, size.height))
        self._pin(size.width, size.height)

    def refit(self):
        # shrink to the content after something was hidden; the bottom edge stays put
        self.win.resize(1, 1)

    def follow(self, revealer):
        # refit on every frame of a revealer's slide, so the card grows and shrinks smoothly
        def step(*_):
            self.win.resize(1, 1)
            return revealer.get_child_revealed() != revealer.get_reveal_child()
        self.win.add_tick_callback(step)

    def _spot(self, width, height):
        px, area = self.anchor
        x = min(max(px - width // 2, area.x + 10), area.x + area.width - width - 10)
        return x, area.y + area.height - height - 10

    def _pin(self, width, height):
        # GTK resizes from the top-left corner and skips a move to the position it last asked for,
        # even when the window was moved since, so the X window is placed directly
        gw = self.win.get_window()
        if gw is not None and self.anchor is not None:
            spot = self._spot(width, height)
            if tuple(gw.get_position()) != spot:
                gw.move(*spot)

    def _grab(self, tries):
        gw = self.win.get_window()
        if not self.win.get_visible() or gw is None:
            return False
        seat = Gdk.Display.get_default().get_default_seat()
        status = seat.grab(gw, Gdk.SeatCapabilities.ALL, True, None, None, None, None)
        if status != Gdk.GrabStatus.SUCCESS and tries > 0:
            GLib.timeout_add(30, self._grab, tries - 1)
        return False

    def close(self):
        Gdk.Display.get_default().get_default_seat().ungrab()
        self.win.hide()

    def _press(self, w, ev):
        alloc = w.get_allocation()
        if not (0 <= ev.x < alloc.width and 0 <= ev.y < alloc.height):
            self.close()
        return False

    def _key(self, w, ev):
        if ev.keyval == Gdk.KEY_Escape:
            self.close()
            return True
        return self.on_key(ev.keyval)


def work_area(display, monitor):
    # GDK applies the panel struts to the primary monitor only; the other monitors carry copies
    area = monitor.get_workarea()
    primary = display.get_primary_monitor()
    if primary is not None and monitor != primary and area.equal(monitor.get_geometry()):
        geo, work = primary.get_geometry(), primary.get_workarea()
        area.height -= geo.y + geo.height - work.y - work.height
    # a floating panel reserves no strut; xfwm4's bottom margin is what keeps windows above it
    geo = monitor.get_geometry()
    if area.y + area.height == geo.y + geo.height:
        area.height -= bottom_margin()
    return area


def bottom_margin():
    try:
        out = subprocess.run(['xfconf-query', '-c', 'xfwm4', '-p', '/general/margin_bottom'],
                             capture_output=True, text=True, timeout=2).stdout
        return int(out.strip() or 0)
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0


def sh(args, done=None):
    """Runs a command without blocking the main loop; done(stdout) receives the output."""
    launcher = Gio.SubprocessLauncher.new(Gio.SubprocessFlags.STDOUT_PIPE
                                          | Gio.SubprocessFlags.STDERR_SILENCE)
    launcher.setenv('LC_ALL', 'C.UTF-8', True)  # the callers read English output
    try:
        proc = launcher.spawnv(args)
    except GLib.Error:
        if done:
            done('')
        return

    def finish(p, res):
        try:
            _, out, _ = p.communicate_utf8_finish(res)
        except GLib.Error:
            out = ''
        if done:
            done(out or '')
    proc.communicate_utf8_async(None, None, finish)


def label(cls, text='', **props):
    lab = Gtk.Label(label=text, **props)
    for c in cls.split():
        lab.get_style_context().add_class(c)
    return lab


def run(cls, prgname):
    GLib.set_prgname(prgname)
    Gdk.set_program_class('Panel-popup')
    hidden = '--daemon' in sys.argv
    app = cls(hidden)
    app.register(None)
    if hidden and app.get_is_remote():
        sys.exit(0)
    sys.exit(app.run([sys.argv[0]]))
