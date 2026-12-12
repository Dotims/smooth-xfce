# Troubleshooting

Problems this desktop has run into, why they happened and what fixed them. Most fixes are already
in place; the entries explain them and help when something similar comes up.

## Compositor and windows

### A dragged browser tab trails behind the mouse (NVIDIA)

With picom's GL backend and vsync, the NVIDIA driver makes the X server wait on a sync fence every
frame, so xfwm4 applied Chrome's tab-drag moves 45 to 140 ms late. The fix is the driver's
composition pipeline on every monitor: `files/system/30-nvidia.conf` for the next login, plus the
live metamode install.sh sets. A dragged tab then follows in about 10 ms, at the cost of a few
watts at idle. To undo it, remove the option from the X config and the metamode.

### A busy terminal flashes its previous frame (NVIDIA)

With `use-damage`, picom repaints only the part of the screen that changed. On the NVIDIA driver
(620, composition pipeline on, monitors at 120 and 75 Hz) a change in a window then reached only
every other frame: as soon as something else repainted, a tab title, the clock or a video, the
screen alternated between the window before and after its last change until the window changed
again. A terminal that streams text looked like it stuttered and flickered. About one in five
visible changes of a busy Ghostty window went back like that, 35 to 90 times a minute, while the
window's own picture never did; restarting picom changed nothing. install.sh sets
`use-damage = false` on an NVIDIA desktop, picom repaints the whole screen on every change, and
the same measurement counts none.

To measure it, record one window twice at the same time with ffmpeg's `x11grab`: once with
`-window_id`, which reads the window's own picture before the compositor, and once as the screen
region it covers. A frame equal to the one two frames back, with a different one between them, is
a step back; when only the screen recording has them, the compositor is at fault and not the app.

### A window dragged to the other monitor is cut off

xfwm4's tiling on move treats every monitor edge as a screen edge, the one two monitors share
included. Within 10 px of it the dragged window is tiled to half a monitor, and restored a few
pixels later. Ghostty (GTK 4, OpenGL) keeps drawing for the tiled size after that round trip, so
part of the window is missing until the button is released. `tile_on_move` is off for that reason;
the tiling keys still work. xfwm4 4.20 has no setting for the shared edge alone (`clientMoveTile`
in `src/moveresize.c` checks the edges of the monitor under the pointer).

### Stacked shadow rings stay on screen after a shaped window shrinks

picom 13 does not repaint a window's old shadow when only its XShape cut changes; the Openbar
island left rings of old shadows behind. Its rule turns shadow and blur off. Do the same for any
other window that changes its shape.

### A window's open animation never plays

The app resizes or moves itself right after it appears (Ghostty does), and that cuts the `open`
animation off. Open scripts need `suppressions = [ "size", "position" ]`.

### The second half of a multi-step animation is cut off

picom ends an animation after its longest `duration` and ignores delays. Add a variable whose
duration covers the whole script, like `var-span` in the terminal scripts.

### A rule with `animations = ()` still animates

An empty list adds nothing, and the scripts from earlier rules stay for every trigger. Claim the
triggers with a script that has no output variables, as described in
[animations.md](animations.md#how-the-rules-combine).

### A menu or tooltip plays a window's open animation

The rule matches only the class, and an app's menus and tooltips share it. Add a `window_type`
check to the rule.

### Two compositors, double shadows or flicker

Another autostart entry also starts picom. install.sh hides every autostart entry that runs picom
except its own `picom.desktop`.

### An app with a GTK header bar gets no picom shadow

Client-side decorated windows (those with `_GTK_FRAME_EXTENTS`) draw their own shadow and corners,
so picom leaves them alone. Chrome is the exception: its frame only reserves a 4 px edge, so a rule
gives it picom's corners and shadow back.

### Windows jump in brightness when focus changes

picom cannot animate dimming, so inactive windows are not dimmed at all.

## Panel

### The status button is empty or shows text after login

At login genmon can run before the quick settings daemon has drawn its first image. `status-icons`
always prints an image, a transparent placeholder until the first real one, because a genmon that
once got text never switched to the image. It also never starts the daemon: the daemon would
inherit genmon's pipes and genmon would wait forever.

### Night Light seems to be missing

Its switch is the Night Light tile in quick settings, behind the status button, and nothing on the
panel used to say so: the moon tray icon of the old night-shift app was removed as a duplicate, so
the warmth looked like it had no control. The status button now carries a moon while the night
light is on, and its tooltip gives the temperature. If the moon is there but the screen is cold,
something reset the gamma; opening quick settings and moving the warmth slider applies it again.

### The status button is gone

No Wi-Fi, Bluetooth and volume icons by the clock, so no volume slider, output picker or Night
Light either. The scripts and the quick settings daemon still run, but plugin 24 has dropped out of
the panel's config. xfce4-panel deletes a plugin for good when its "Plugin unexpectedly left the
panel" dialog gets any answer but Execute, and Remove in the plugin's right-click menu does the
same. The dialog comes up when a plugin restarts more than once within a minute. Here that happened
while video renders had filled `/tmp`, which lives in memory: the button's process aborted five
times in three minutes, and the panel, the session manager and the desktop with it.

The quick settings daemon now puts the button back by itself, see
[Panel guard](components.md#panel-guard), and warns before `/tmp` is full. `panel-heal` does one
repair by hand. If the button stays away, look for `~/.config/desktop-look/no-panel-heal`, and
check that the daemon runs (`pgrep -f quick_settings.py`).

By hand: if `xfconf-query -c xfce4-panel -p /panels/panel-1/plugin-ids` has no 24, run
`install.sh --panel` for the whole layout, or add only the button (the id order is panel-1 in
`files/xfconf/xfce4-panel.xml`):

```sh
q() { xfconf-query -c xfce4-panel "$@"; }
q -p /plugins/plugin-24 -n -t string -s genmon
q -p /plugins/plugin-24/command -n -t string -s "$HOME/.local/bin/status-icons"
q -p /plugins/plugin-24/update-period -n -t int -s 2000
q -p /plugins/plugin-24/use-label -n -t bool -s false
q -p /plugins/plugin-24/enable-single-row -n -t bool -s true
q -p /plugins/plugin-24/font -n -t string -s "Inter SemiBold 9.5"
q -p /panels/panel-1/plugin-ids -rR
q -p /panels/panel-1/plugin-ids -n -a $(for i in 23 3 1 15 2 31 6 24 7 8 20; do printf -- '-t int -s %s ' $i; done)
xfce4-panel -r
```

### The sound moved to a device I did not pick

A Bluetooth speaker or headphones take the sound over when they connect, and give it back when they
leave. `Super+O` picks another output at any time. To switch the following off, create an empty
`~/.config/desktop-look/no-bluetooth-follow`.

### Tray icons look old-style or ignore the hidden list

nm-applet and blueman started before the panel's StatusNotifier watcher fall back to legacy tray
icons, which the tray's hidden list cannot match. `after-tray` waits up to 30 s for the watcher
before starting them.

### `install.sh --panel` brings the old layout back

xfconfd keeps the panel channel in memory and writes it back over the new file. install.sh quits
the panel and stops xfconfd before copying the layout.

### The dock moves when the song changes

The now-playing slot has a fixed width, and an invisible progress bar fills what the text leaves
free. If the dock moves, compare `SLOT` in `bin/now-playing` with the width the text really takes.

### A popup floats above the panel after a list was expanded

GTK skips a move to the position it asked for last, even when the window has moved since.
`popup.py` places the X window directly and keeps its bottom edge on the panel.

## Shortcuts and apps

### Super+Tab does nothing

skippy-xd's client and daemon meet on a fifo named after `DISPLAY`, and autostart, shortcuts and
terminals hand out `:0` and `:0.0` differently. Always start it through the `skippy` wrapper, which
strips the screen number. install.sh also removes xfwm4's own `Super+Tab` binding.

### Super+L does not open this lock screen

`xflock4` runs xfce4-session's `LockCommand`. Check that it points at `lock-now`:

```sh
xfconf-query -c xfce4-session -p /general/LockCommand
```

### Super+V shows an empty clipboard history

The user manager starts clipmenud at login, before the X session has passed it `DISPLAY`, and
clipmenud stops with "The X display is unset". systemd used to give up after five tries in three
seconds, so nothing was recorded until the next login. The drop-in now retries every second for
90 s. If it is down anyway:

```sh
systemctl --user reset-failed clipmenud
systemctl --user start clipmenud
```

### Shift+Super+Left or Right does not move the window

xfwm4 only moves a window to a monitor whose edge meets the current monitor's edge exactly. Check
`xrandr --listmonitors`: side by side, the second monitor's x offset has to equal the first one's
width, with no gap and no overlap. Fix the layout in Settings, Display.

### Shift+Super+T copies wrong or no text

`screen-text` reads with tesseract, in the languages it has data for: `tesseract --list-langs`.
Add one with its `tesseract-data-<code>` package, for example `tesseract-data-pol`. Drag a little
wider than the text; letters cut by the edge of the region are lost. Symbols that a font joins
into one sign, like the arrow of `=>` in a programming font, come out wrong.

### A film stutters

Open the stats with `i` while it plays. The Video line should end in `HW:` and the name of a
hardware decoder (`nvdec-copy` on NVIDIA); without it the processor decodes, and a 4K or AV1 file
may be more than it keeps up with. "Dropped Frames" counts what the decoder and the output
skipped. mpv does not learn the monitor's refresh rate inside Celluloid (the stats list none under
Display), so `video-sync=display-resample`, which the earlier mpv setup used, has nothing to time
the frames by and is not set.

### A `volume` line in Celluloid's mpv.conf does nothing

Celluloid keeps the volume itself and restores the last one at every start, over whatever
`mpv.conf` says. `volume-max` does apply: the keys go up to 150%.

### Thunar's "Open Terminal Here" opens Ghostty in the home folder

Ghostty only honors the folder as `--working-directory`. The exo helper runs `ghostty-here`, which
passes it.

### A file dialog keeps the old look

An app reads `~/.config/gtk-3.0/gtk.css` once, when it starts, so a running one keeps the style it
started with. Chrome does not draw its dialog itself: it asks xdg-desktop-portal-gtk, and that
service is what has to start again. Chrome can stay open:

```sh
systemctl --user restart xdg-desktop-portal-gtk.service
```

Apps built on GTK 4 (Celluloid) and on Qt draw their own dialogs and do not read this file.

### A file dialog opens on Recent, without a path

`gsettings get org.gtk.Settings.FileChooser startup-mode` should say `cwd`; install.sh sets it.
With `recent` a dialog starts on the list of recent files, where no folder is open, so there is no
path to show until one is picked in the side pane.

### Thunar's list scrolls sideways or a column is far too wide

Thunar saves a column's width every time it changes. Drag the column's edge in the header back, or
run the two `last-details-view` lines of install.sh again; in Thunar they are View, Configure
Columns, with "Automatically expand columns as needed" off. A window that was open before the
change keeps its old widths until it is closed, and the columns add up to 700 px, so with the side
pane a window narrower than about 860 px still scrolls.

### Thunar has no Trash or misses a USB drive

The trash, drives and phones come from gvfs, and an app loads gvfs when it starts. A Thunar that
was running before gvfs was installed goes without them: `thunar -q` stops it and closes its
windows, and the next one starts fresh. Logging out and back in does the same. If they still do
not show, check `pacman -Q gvfs gvfs-mtp`. For a drive that does not mount by itself, open
`thunar-volman-settings` and turn on mounting removable drives when they are plugged in.

### Videos have no thumbnails

Thunar asks tumbler for thumbnails, and tumbler hands videos to ffmpegthumbnailer: check
`pacman -Q ffmpegthumbnailer`, and that Thunar's Preferences, Display, Show thumbnails is not
Never. A video that failed once, for example before ffmpegthumbnailer was there, is remembered and
not tried again. Delete the failures and stop tumbler; D-Bus starts it again when Thunar next asks:

```sh
rm -rf ~/.cache/thumbnails/fail
pkill -x tumblerd
```

### Ctrl+R is the old history search

`shell.bash` sets up fzf when a terminal starts, so a terminal opened before keeps bash's own
search: open a new one. If a new one has it too, check `command -v fzf` and that the last lines of
`~/.bashrc` source `~/.local/share/desktop-look/shell.bash`. The same goes for `z`, `ll` and the
long history. Close the terminals that were open before as well: each still keeps bash's default
of 500 commands and, when it exits, cuts the history file down to its own last 500.

### Handy crashes at login

Handy rewrites its own autostart entry to a binary that only works inside `AppRun`. install.sh
turns Handy's autostart off and adds its own entry that runs `AppRun`.

## Lock screen

### The lock screen flashes "PLEASE FIX!" or black

The obscurer window flashed while picom unmapped the lock windows out of order, so `lock-now` sets
`XSECURELOCK_COMPOSITE_OBSCURER=0`. A black flash on the first key came from mapping the prompt
before GTK had drawn it; the first frame is now rendered up front and set as the window background.

### The password prompt shows on one monitor only

GTK's monitor list skips an output that reads as disconnected for a moment. The prompt uses
RandR's list, the one xsecurelock uses, and checks it every second.

### The prompt hangs on "checking"

`authproto_pam` retries a wrong password by itself and asks again in the same process. The module
treats a new prompt after a sent password as "wrong".

### The lock screen module itself breaks

Any Python error, also inside a GTK callback, replaces the module with xsecurelock's stock
`auth_x11` prompt, so the screen still unlocks. If even that fails, switch to a text console
(`Ctrl+Alt+F2`), log in and run `pkill -x xsecurelock`.

## Calendar

### No events in the calendar

Check that `~/.config/desktop-look/google-calendars.json` is valid JSON, that every `url` is the
calendar's *secret address in iCal format*, and that `python-icalendar` and
`python-recurring-ical-events` are installed. Offline, the popup shows the last copy from
`~/.cache/desktop-look/gcal/`.

## Icons and fonts

### Thunar's small folder icons are grey outlines

WhiteSur-dark has no colored folders below 32 px. The icon theme has to be WhiteSur-Night, the
overlay `make-icon-overlay` builds, not WhiteSur-dark itself.

### Apps show generic icons after install.sh

The icon theme is set to WhiteSur-Night, but the overlay was never built. Before 2026-12-01
install.sh looked for WhiteSur-dark only in `~/.local/share/icons`, so a WhiteSur installed from a
package in `/usr/share/icons` failed with "no WhiteSur-dark". The overlay now always goes to
`~/.local/share/icons` and links to WhiteSur-dark wherever it is:

```sh
make-icon-overlay /usr/share/icons
```

### Apps fall back to DejaVu

fontconfig preferred Noto, which is not installed. `fonts.conf` puts Inter and JetBrains Mono
first.

## Repository and testing

### snapshot.sh leaves `files/` half empty

It empties `files/` before copying. A missing source used to stop it halfway; a missing config now
keeps its last committed copy. If it stops anyway, `git checkout -- files` restores the tree.

### A setting disappears from settings.txt after a snapshot

snapshot.sh writes `settings.txt` from its own property list. Add the property there, not only to
the file.

### GTK apps crash after a test session

A nested test session that shared `XDG_RUNTIME_DIR` deleted `/run/user/$UID/at-spi/bus_0`, and GTK3
apps started afterwards crash in the accessibility bridge. Kill `at-spi-bus-launcher` (running apps
survive) and start the bus again:

```sh
gdbus call --session --dest org.a11y.Bus --object-path /org/a11y/bus \
  --method org.a11y.Bus.GetAddress
```

[development.md](development.md#testing-without-touching-your-session) shows how to keep test
sessions apart.
