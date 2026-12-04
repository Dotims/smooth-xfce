# The next calendar event for a panel without now playing: a bar in the calendar's colour and two
# lines, set like the track's title and artist. The calendar daemon writes a ready genmon answer
# here and `next-event` only prints it. The slot keeps one width, so the dock stays in the middle.
import datetime as dt
import math
import os
import zlib

import cairo
from gi.repository import GLib

from now_playing_art import ARTIST_FG, NBSP, text_lines

OUT = os.path.join(os.environ.get('XDG_RUNTIME_DIR', '/tmp'), 'next-event')
POPUP = os.path.expanduser('~/.local/bin/calendar-popup')
SLOT = 251  # px of text plus the filler after it, as in now-playing
AHEAD = 6  # days to look ahead; a weekday names the day without repeating today's
SOON = STARTED = 10  # minutes: amber this long before the start, "now" this long after it
EVERY = 20  # seconds between two looks at the clock
BAR = (4, 26)
COLORS = {'c0': '#7aa2f7', 'c1': '#9ece6a', 'c2': '#e0af68', 'c3': '#7dcfff', 'routine': '#bb9af7'}
AMBER = '#e0af68'
FILLER = """.genmon_progressbar {{ min-width: {}px; opacity: 0; }}
.genmon_progressbar trough, .genmon_progressbar progress {{ min-width: 0; min-height: 0; padding: 0;
  margin: 0; border: none; background: none; box-shadow: none; }}
"""


def bar(name, color):
    """The mark before the text, as in the agenda; `none` is clear and only keeps the width."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, *BAR)
    if color:
        cr, (w, h) = cairo.Context(surf), BAR
        cr.arc(w / 2, w / 2, w / 2, math.pi, 2 * math.pi)
        cr.arc(w / 2, h - w / 2, w / 2, 0, math.pi)
        cr.close_path()
        cr.set_source_rgb(*(int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)))
        cr.fill()
    surf.write_to_png(os.path.join(OUT, f'bar-{name}.png'))


def esc(text):
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


class NextEvent:
    def __init__(self, events, text):
        """events(first, last) lists the calendars' events; text() is the strings of the language."""
        os.makedirs(OUT, mode=0o700, exist_ok=True)
        for name, color in COLORS.items():
            bar(name, color)
        bar('none', None)
        self.events, self.text = events, text
        self.coming, self.day, self.last = [], None, ()
        GLib.timeout_add_seconds(EVERY, lambda: self.render() or True)
        self.reload()

    def reload(self):
        """After a sync and at midnight: the timed events of the coming week."""
        self.day = dt.date.today()
        found = self.events(self.day, self.day + dt.timedelta(days=AHEAD))
        self.coming = sorted((e for e in found if e.start), key=lambda e: e.start)
        self.render()

    def pick(self, now):
        # an event leaves the slot STARTED minutes in: by then you are in it and want the next one
        late = now - dt.timedelta(minutes=STARTED)
        return next((e for e in self.coming if e.end > now and e.start > late), None)

    def when(self, e, now, t):
        """The second line, and whether it is close enough to stand out."""
        mins, days = (e.start - now).total_seconds() / 60, (e.day - now.date()).days
        if mins <= 0:
            return f"{t['now']} · {t['until'].format(f'{e.end:%H:%M}')}", True
        if days == 0 and mins <= 60:
            return f"{e.start:%H:%M} · {t['in_min'].format(math.ceil(mins))}", mins <= SOON
        if days == 0:
            return f'{e.start:%H:%M}–{e.end:%H:%M}', False
        day = t['when'][1] if days == 1 else t['weekdays'][e.day.weekday()]
        return f'{day.capitalize()} {e.start:%H:%M}', False

    def render(self):
        now = dt.datetime.now()
        if now.date() != self.day:
            return self.reload()
        e, t = self.pick(now), self.text()
        state = None
        if e is not None:
            line, soon = self.when(e, now, t)
            same_day = [x for x in self.coming if x.day == e.day and x.start >= e.start][:4]
            head = [] if e.day == now.date() else [
                f"{t['weekdays'][e.day.weekday()].capitalize()}, {e.day.day} "
                f"{t['months_of'][e.day.month - 1]}"]
            tip = head + [f'{x.start:%H:%M}–{x.end:%H:%M}  {x.title}' for x in same_day]
            state = (e.title, line, soon, e.cal.color, e.start, tuple(tip))
        if state != self.last:
            self.last = state
            self.write(state)
        else:
            # `next-event` takes a file this daemon stopped touching for out of date
            try:
                os.utime(os.path.join(OUT, 'genmon'))
            except OSError:
                pass

    def write(self, state):
        if state is None:
            # the same parts as with an event, only blank and wider than a button's least width, so
            # the slot is exactly as wide
            width, lines = text_lines(NBSP * 16, '')
            parts = [f"<img>{OUT}/bar-none.png</img><click>true</click>",
                     f'<txt>{lines[0]}\n{lines[1]}</txt><txtclick>true</txtclick>', '<bar>0</bar>',
                     '<css>' + FILLER.format(max(SLOT - width, 0))
                     + '.genmon_valuebutton, .genmon_imagebutton { background: none; box-shadow: none; }'
                     + '</css>', '<tool></tool>']
        else:
            title, line, soon, color, start, tip = state
            width, lines = text_lines(title, line, AMBER if soon else ARTIST_FG)
            # a new event fades in; the animation is named after it, so GTK plays it once
            name = f'ne{zlib.crc32(f"{title}{start}".encode())}'
            parts = [f'<img>{OUT}/bar-{color}.png</img><click>{POPUP}</click>',
                     f'<txt>{lines[0]}\n{lines[1]}</txt><txtclick>{POPUP}</txtclick>', '<bar>0</bar>',
                     '<css>' + FILLER.format(max(SLOT - width, 0))
                     + f'.genmon_valuebutton {{ animation: {name} 380ms ease-out; }}\n'
                     + f'@keyframes {name} {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}</css>',
                     '<tool>' + esc('\n'.join(tip)) + '</tool>']
        tmp = os.path.join(OUT, 'genmon.tmp')
        with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as f:
            f.write('\n'.join(parts) + '\n')
        os.replace(tmp, os.path.join(OUT, 'genmon'))
