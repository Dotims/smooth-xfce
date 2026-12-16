# Components

What each part of the desktop does, which files make it and how it works inside. Paths are
relative to `files/`. How the parts fit together is in [architecture.md](architecture.md).

- [Panel](#panel)
- [Now playing](#now-playing)
- [Status button and quick settings](#status-button-and-quick-settings)
- [Calendar](#calendar)
- [Lock screen](#lock-screen)
- [Launcher and menus](#launcher-and-menus)
- [Windows and workspaces](#windows-and-workspaces)
- [Terminal](#terminal)
- [Files, icons and fonts](#files-icons-and-fonts)
- [Notifications and on-screen labels](#notifications-and-on-screen-labels)
- [Cheat sheet](#cheat-sheet)
- [Touchpad](#touchpad)
- [Screenshots](#screenshots)
- [Video player](#video-player)
- [Login and boot](#login-and-boot)
- [Extras](#extras)

## Panel

Files: `xfconf/xfce4-panel.xml`, `share/panel_monitors.py`, `config/gtk-3.0/gtk.css`,
`config/xfce4/panel/docklike-2.rc`, `bin/panel-spacer`, `bin/next-event`, `share/next_event.py`.

One xfce4-panel bar, 99% of the screen wide, floating 10 px above the bottom edge. From left to
right: now playing (genmon), the Arch menu button (Whisker menu), the dock (docklike plugin), the
tray, the status button (genmon) and the clock.

- picom draws the bar's 16 px corners and its shadow, and blurs what is behind it. The glass tint,
  `rgba(26, 27, 38, 0.82)`, is in gtk.css. Plugins run in their own wrapper windows, so gtk.css
  gives those the same background.
- A floating panel reserves no screen space (no strut). xfwm4's `margin_bottom` of 72 px keeps
  maximized and tiled windows above it, and the popups and `grid-windows` subtract the same margin.
- The dock marks running apps with dots, grows icons on hover and lists an app's windows with
  thumbnails when you hover it. Every dock lists the windows of all monitors, so clicking an app
  that is open on another monitor raises it instead of starting a new one.
- With `install.sh --panel` on a machine with several monitors, `panel_monitors.py` pins the main
  panel to the primary monitor and adds a copy with the menu, dock and clock on every other one.
  The [next calendar event](#next-event) takes the place of the music slot there, and a
  `panel-spacer` before the clock balances it, so both docks stand at the same spot.

## Now playing

Files: `bin/now-playing`, `share/now_playing_art.py`.

Spotify's cover, title and artist on the left of the panel. A click plays or pauses; the media keys
skip tracks.

- genmon runs `now-playing` every 2 s. It reads `playerctl -p spotify metadata` and prints the
  cover, two lines of Pango markup, the click command and a block of CSS.
- The slot always has the same width (`SLOT`): an invisible progress bar fills whatever the text
  leaves free. Without it the dock in the middle would move whenever the title changed or Spotify
  quit.
- For a new track `now_playing_art.py` fits the title and artist into 236 px with Pango, using the
  panel's dpi and hinting, and a detached copy downloads the cover and rounds it, so a slow network
  never stalls the panel. Both are cached per track.
- Paused, the cover shrinks to 82% and everything dims to half. A new track fades in and its cover
  pops in. The CSS animation name changes with the track, so GTK plays it once and not on every
  refresh.

## Status button and quick settings

Files: `bin/status-icons`, `share/status_bar.py`, `bin/quick-settings`, `share/quick_settings.py`,
`share/popup.py`, `share/sound.py`, `share/resources.py`, `share/panel_heal.py`, `bin/panel-heal`,
`bin/volume`, `bin/sound-output`.

The status button is a single image: Wi-Fi (or a wired icon), Bluetooth while a device is
connected, a moon while the night light is on, the sound, and a battery with the level drawn
inside it. The sound icon says where the
sound goes: headphones, a display, or a speaker whose waves show the level. Muted wins over all
three. A warning triangle joins them while memory, `/tmp` or a disk is about to run out. The icons
are Adwaita's filled symbolic ones, which stay soft at 16 px, with Qogir as the fallback.

Clicking it opens quick settings:

| Part | Backend |
| --- | --- |
| Wi-Fi tile and network list (an Ethernet tile without a Wi-Fi card) | `nmcli` |
| Bluetooth tile and device list | `bluetoothctl` |
| Do not disturb | xfconf, `xfce4-notifyd` `/do-not-disturb` |
| Night light tile and warmth slider | `redshift -P -O <kelvin>`, state in `~/.config/night-shift.json` |
| Volume slider, output picker, per-app mixer | `pactl` (the mixer refreshes every 1.5 s while it is open) |
| Brightness slider, only with a backlight | `brightnessctl` |
| Battery, or the computer name and uptime | upower, `/proc/uptime` |
| Buttons: settings, lock, screen off, power | `xfce4-settings-manager`, `lock-now`, `xset dpms force off`, `rofi-power` |

The mixer has one row per program. A virtual sink with the property `desktop-look.app` (the app's
binary) and `desktop-look.app-part` (a label) becomes a row of its own, named like "Vesktop - chat",
whose slider sets that sink's volume; it is left out of the output picker, and the streams playing
into it get no separate row. This lets one app's parts, such as a voice call and its notification
sounds sent to two loopback sinks, have separate volumes.

Lists slide open under their tile, and the window resizes with them on every frame while its
bottom edge stays on the panel. `QUICK_SETTINGS_DEMO=1` fills everything with sample values for
screenshots.

The daemon applies the saved night light again when it starts and when a monitor comes back; nothing
else restores the warmth after a login.

### Sound

`sound.py` keeps one `pactl subscribe` running and reads the level or the outputs again when an
event names a sink, a card or the server. The status button follows a change at once and nothing
polls.

- **Kind of output.** Headphones when the name, description or active port says so (headphone,
  headset, earbuds, AirPods), and for a USB card that also has a microphone. A display for HDMI and
  DisplayPort. Everything else is a speaker. A virtual sink such as an equalizer counts as the
  device it plays into, found through `node.link-group`.
- **Bluetooth.** An output of a Bluetooth device that was not there a moment ago becomes the
  default, so a speaker or headphones take the sound over when they connect. The output from before
  is remembered. When the device leaves for good while it was playing, the sound goes back there,
  unless you picked another output yourself in the meantime (WirePlumber's
  `default.configured.audio.sink` then no longer names the device). A device that changes its
  profile drops its output and brings it back within seconds, so 10 s of grace keep that from
  counting as leaving or connecting. An empty `~/.config/desktop-look/no-bluetooth-follow` switches
  the following off.
- **Picking an output.** `Super+O` runs `sound-output`: the outputs in the launcher with the
  current one selected. The mixer's per-app sinks are left out. The icons come from
  `$XDG_RUNTIME_DIR/status-icons/outputs`, where the daemon writes each output's kind.
- **Volume keys.** `volume up|down|mute|mic` changes the level with pactl and asks the daemon to
  show it [on screen](#notifications-and-on-screen-labels). `up` stops at 100% and leaves a level
  that was set higher elsewhere alone. Without the daemon it falls back to one notification that
  updates in place.

### Warnings

`resources.py` looks every 10 s at what makes a desktop fall over without a word:

| What | Warns | All clear |
| --- | --- | --- |
| `/tmp`, when it is a filesystem of its own | 85% used | below 75% |
| `/` and the disk under your home | 95% used | below 92% |
| Memory | tasks waited for memory during 20% of the last 10 s, twice in a row (the kernel's pressure figure), or under 5% of RAM is available with under 10% of swap free | pressure under 5% for a minute |

One incident gives one notification, critical so that it stays on screen and passes Do Not
Disturb. It names the biggest users: the three largest entries of a `/tmp` kept in memory, or the
three programs holding the most memory. The status button carries the triangle until the incident
is over, and its tooltip says which one it is.

### Panel guard

xfce4-panel deletes a plugin from its config when its "plugin left the panel" dialog gets any
answer but Execute. `panel_heal.py` puts the status button and now playing back: it finds the main
panel (the one with the tray), writes the plugin's properties, adds its id after the tray (now
playing goes first on the panel) and restarts the panel. The daemon checks 15 s after it starts,
5 s after any change to the panel's plugin lists (xfconf's `PropertyChanged` signal) and every
10 minutes. It repairs at most once in 10 minutes and three times per run, so a plugin that keeps
crashing does not bring its dialog back forever. `panel-heal` runs one repair by hand, and an empty
`~/.config/desktop-look/no-panel-heal` switches all of it off.

## Calendar

Files: `bin/calendar-popup`, `share/calendar_popup.py`, `share/popup.py`.

Clicking the clock opens a month grid that starts on Monday. Polish public holidays are red (Easter
and the feasts that depend on it are computed) and the next day off sits at the bottom. EN/PL in
the footer, or the L key, switches the language; the choice is saved in
`~/.config/desktop-look/calendar.json`.

Google calendars are optional. List them in `~/.config/desktop-look/google-calendars.json`:

```json
[{"url": "<secret address in iCal format>", "account": "you@gmail.com"},
 {"url": "<another secret address>", "account": "you@gmail.com", "routine": true}]
```

- Each feed is fetched every 10 minutes, and again on open when the data is older than 3 minutes.
  The last good copy stays in `~/.cache/desktop-look/gcal/` (600) for offline starts.
- Days with events get a dot, the agenda shows today or the day you click, and "coming up" lists
  the next three events within 60 days. Clicking an event opens that day in Google Calendar,
  signed in as the calendar's `account`.
- A `routine` calendar (a timetable) appears only in the day's agenda, so the dots keep meaning
  something.
- Without the file, or without `python-icalendar` and `python-recurring-ical-events`, the popup is
  a plain calendar.

The secret address gives read access to the calendar: keep the file at mode 600 and out of git.

### Next event

The panel of a second monitor shows the next event where the main panel shows the track: a bar in
the calendar's colour, the title, and when it is. Set like now playing, it reads as part of the
same bar, and a click opens the calendar.

- The second line says how far off it is: `14:00–16:00` later today, `10:00 · in 25 min` within
  the hour, amber from 10 minutes before, `now · until 12:00` for the first 10 minutes. After that
  the slot moves on to the next event, since you are in that one by then. A later day reads
  `Tomorrow 09:00` or `Tuesday 10:15`; it looks six days ahead, so a weekday never means today.
  The tooltip lists that day's next events.
- Timed events only, routine calendars included: all-day events say little about the next hour.
- The calendar daemon works it out, from the calendars it already holds, every 20 s, and writes a
  ready genmon answer to `$XDG_RUNTIME_DIR/next-event/` (600). `next-event` only prints it, and
  prints an empty slot when the file is older than 90 s, so a stopped daemon never leaves an old
  time on the panel.
- The slot keeps one width, filled by an invisible bar as in now playing, so the dock stays still
  whether there is an event or not.

## Lock screen

Files: `bin/lock-now`, `libexec/xsecurelock/saver_glass`, `libexec/xsecurelock/auth_glass`,
`share/lockscreen.py`, `bin/lock-bg-make`.

[xsecurelock](https://github.com/google/xsecurelock) does the locking: it grabs the input, covers
every monitor and runs the password check. This project only draws its two screens.

- **Idle screen** (`lockscreen.py saver`): clock, date and the Spotify track on the blurred
  wallpaper.
- **Prompt** (`lockscreen.py auth`, started by the first key): the same screen with a pill of dots
  on every monitor. It reads RandR's monitor list every second, so a monitor that drops out and
  comes back still gets the prompt. A wrong password shakes the pill, Caps Lock shows a warning,
  and after 120 s without a key the prompt gives way to the idle screen again.
- **Password check**: xsecurelock's `authproto_pam`, so PAM decides. After one unlock with Enter
  the module stores the password's length and an scrypt digest in
  `~/.local/state/desktop-look/unlock-key` (600). From then on the right password unlocks as soon
  as it is typed, and a wrong one of the same length is never sent to PAM, so it cannot count
  towards a faillock lockout.
- **Safety net**: any Python error, also inside a GTK callback, replaces the module with the stock
  `auth_x11` prompt, so a bug never leaves the screen locked without a way in.
- `lock-now` sets `XSECURELOCK_COMPOSITE_OBSCURER=0`: with picom running, the obscurer window
  flashed its "PLEASE FIX!" text while the lock windows went away.
- `lock-bg-make` renders `~/.cache/lock-bg.png` from the current wallpaper: blurred, then darkened
  to a fixed mean brightness, so a dark wallpaper keeps its shapes and a bright one still lets the
  clock read. Run it again after changing the wallpaper.
- `lock-saver` is the earlier idle screen (mpv showing the background); `lock-now` no longer uses
  it.

## Launcher and menus

Files: `config/rofi/config.rasi`, `config/rofi/spotlight.rasi`, `bin/rofi-power`,
`bin/clipboard-menu`.

`Super+Space` opens rofi in a Spotlight style with tabs for apps, windows, files, a calculator and
emoji; Tab moves between them. The same theme serves the calculator (`Super+C`, Enter copies the
result), emoji (`Super+;`), the power menu (`Super+Esc`, which asks before logging out, restarting
or shutting down) and the clipboard history (`Super+V`, clipmenu).

## Windows and workspaces

Files: `themes/themes.tar.gz` (Qogir-Dark-Night), `config/gtk-3.0/gtk.css`,
`config/skippy-xd/skippy-xd.rc`, `bin/skippy`, `bin/grid-windows`, `bin/ws`, `bin/osd`.

- xfwm4 draws the Qogir-Dark-Night frame with minimize, maximize and close only. Its own compositor
  is off; picom does the blur, shadows, corners and [animations](animations.md). On an NVIDIA
  desktop it repaints the whole screen on every change, because partial repaints
  [flashed stale frames](troubleshooting.md#a-busy-terminal-flashes-its-previous-frame-nvidia).
- `Alt+Tab` is xfwm4's switcher, restyled in gtk.css as icons on a navy glass card with the window
  title below. Previews are off: without xfwm4's compositor they were drawings of empty windows.
- `Super+Tab` opens skippy-xd with every window at once. The `skippy` wrapper strips the screen
  number from `DISPLAY`, because the client and the daemon find each other through a fifo named
  after it.
- `Super+G` runs `grid-windows`, which lays out every visible window of the workspace in an even
  grid with 10 px gaps. `Super+U`, `I`, `J`, `K` tile a window to a corner and `Super+Left` and
  `Right` to a half.
- Dragging a window to a screen edge does not tile or maximize it (`tile_on_move` is off). xfwm4
  counts the edge two monitors share as a screen edge too, so a drag across it resized the window
  on the way.
- `Shift+Super+Left` and `Right` move the window to the monitor on that side (xfwm4's
  `move_window_to_monitor_*_key`). It keeps its place relative to the monitor, and a maximized or
  tiled window stays so on the new one. xfwm4 only takes a monitor whose edge meets this one's
  exactly, so a gap or an overlap in the display layout makes the keys do nothing.
- Three workspaces: Work, Study and Personal. `ws` switches between them or moves a window, and
  shows the workspace name with `osd`.

## Terminal

Files: `config/ghostty/config`, `config/ghostty/tabs.css`, `bin/ghostty-here`,
`share/ghostty-helper.desktop`, `config/starship.toml`, `config/fastfetch/config.jsonc`,
`config/btop/btop.conf`, `share/shell.bash`.

- Ghostty (`Super+T`) in Tokyo Night with JetBrains Mono Nerd Font 12. Tabs live in the title bar
  with a + button; `tabs.css` dims inactive tabs and puts the active one on a navy pill. New tabs
  keep the current folder, new windows start at home.
- Thunar's "Open Terminal Here" goes through an exo helper to `ghostty-here`, because Ghostty only
  honors the folder as a `--working-directory` flag.
- The drop-down terminal (`` Super+` ``) stays xfce4-terminal in the same colors. It slides in by
  itself in 140 ms.
- Starship, fastfetch and btop use the same palette.

`shell.bash` adds to bash through one line that install.sh appends to `~/.bashrc`, so the rest of
that file stays yours:

- History: 100 000 commands with the time each one ran, written to the file after every command
  (`history -a` in `PROMPT_COMMAND`), so a terminal opened later already has what the others ran.
- fzf: `Ctrl+R` searches the history as you type, `Ctrl+T` puts a file path on the command line
  and `Alt+C` goes into a folder below the current one. fd lists the files, hidden ones included
  and `.git` left out, and bat previews them. The colours are Tokyo Night.
- zoxide: `z part` goes to the most used folder whose path matches, `zi` picks one from a list.
  Every folder you `cd` into counts.
- eza: `ll`, `la` (hidden files too) and `lt` (a tree two levels deep) list with icons and git
  state. `ls`, `cd` and `cat` are unchanged, so habits and scripts keep working.
- bat uses the terminal's own palette (`BAT_THEME=ansi`) and colours man pages (`MANPAGER`).
  install.sh brings man-db and man-pages along.
- Every tool is optional: without it, its part is left out.

## Files, icons and fonts

Files: `config/gtk-3.0/gtk.css`, `config/gtk-3.0/path-sep.svg`, `bin/make-icon-overlay`,
`config/fontconfig/fonts.conf`, `themes/cursor-index.theme`.

- Thunar is restyled in gtk.css with the terminal colors. Its menubar is hidden and the menu sits
  in the toolbar. The side pane is on (`last-side-pane` in `settings.txt`); Ctrl+B hides it.
- Thunar's list keeps set column widths (`last-details-view-fixed-columns`): Name 380 px, Size 80,
  Type 130, Date Modified 110, written by install.sh. The last column takes the space that is
  left, and a name or type that does not fit is cut short. Sized to their content, which is
  Thunar's default, the columns only ever grew: one long file type made Type hundreds of pixels
  wide, the width was saved, and the list scrolled sideways in every folder after that.
- The Open and Save dialogs of GTK 3 apps wear the same colors. That covers Chrome, which has
  xdg-desktop-portal-gtk draw its dialog. The row of folder buttons above the list reads as a
  path: one field, the folders separated by slashes (`path-sep.svg`), the current one in white,
  each still a button. GTK has no setting that shows the path as text all the time; Ctrl+L, or
  typing `/` or `~`, opens a text field with completion.
- install.sh makes a dialog open in the current folder with folders first (`startup-mode` and
  `sort-directories-first` in `org.gtk.Settings.FileChooser`, and the same for GTK 4). By default
  it opens on the Recent list, which shows no location at all.
- The dialogs and Thunar share the shortcuts in their side panes: both read
  `~/.config/gtk-3.0/bookmarks`. When that file is missing or empty, install.sh writes Downloads,
  Documents, Pictures and Videos into it. Dragging a folder into either pane adds one.
- Icons: WhiteSur-Night, an overlay over WhiteSur-dark made by `make-icon-overlay`. WhiteSur-dark
  draws folders as white outlines below 32 px, so the overlay links its colored scalable folders in
  at 16 to 24 px (list views, sidebars) and inherits everything else. The overlay lives in
  `~/.local/share/icons` and works with WhiteSur-dark there or in `/usr/share/icons`.
- Cursor: Bibata Modern Ice, 24 px.
- Fonts: Inter for the interface, JetBrains Mono Nerd Font for monospace. `fonts.conf` puts them
  first for `sans-serif` and `monospace`, so apps without fonts of their own do not fall back to
  DejaVu.
- Default apps, set by install.sh with `xdg-mime`: pictures open in Ristretto (every type its
  desktop file lists; before, each format went to whichever browser had claimed it), plain text,
  Markdown, JSON, YAML, TOML, XML and logs in Mousepad, and source files in VS Code, Code OSS or
  VSCodium when one is installed. A `.ts` file counts as a Qt translation and a `.tsx` file as a
  Tiled tileset in the MIME database, so those two types go to the code editor as well. Video
  belongs to [Celluloid](#video-player).
- Thunar shows the Trash, USB drives and phones in its side pane: gvfs gives GTK apps the trash
  and removable drives, gvfs-mtp phones over MTP. thunar-volman mounts a drive when it is plugged
  in and a disc when it is inserted, without opening a window (`automount-drives` and
  `automount-media` in `settings.txt`).
- Videos get thumbnails: Thunar asks tumbler, the thumbnail service, and tumbler hands videos to
  ffmpegthumbnailer. A file whose thumbnail failed once is remembered in `~/.cache/thumbnails/fail`
  and not tried again; deleting that folder makes tumbler try them all again.

## Notifications and on-screen labels

- xfce4-notifyd uses the Night-Glass theme from `themes/themes.tar.gz`. picom gives notifications
  12 px corners and a short slide in.
- The on-screen display (`share/osd.py`) is a window of the quick settings daemon, so it is ready
  the moment a key asks for it: a glass label low in the middle of the primary monitor. It shows
  the volume as a bar with the number, the microphone state, the output the sound has just moved
  to, a picked colour next to its code, and plain text. `osd "Text"` shows a label for 0.9 s, up
  to 2 s for a long one; `ws` uses it for workspace names, `clipboard-menu` for "Copied" and
  `screen-text` for what it read. Clicks pass through it.

## Cheat sheet

`Super+/` toggles `share/cheatsheet.py`, a glass sheet with every shortcut and gesture. The list
is the `SECTIONS` table at the top of the file, so keep it in step with new shortcuts. Any key or
click closes it.

## Touchpad

Laptops only, from `config/touchegg/touchegg.conf`:

| Gesture | Action |
| --- | --- |
| 3 fingers up | all windows (skippy-xd) |
| 3 fingers down | show the desktop, again to bring the windows back |
| 4 fingers left or right | next or previous workspace |
| 4 fingers up | windows from every workspace |

Chrome on X11 ignores touchpad pinch, so `share/pinch-zoom.c` listens for XInput 2.4 pinch events
and sends fine Ctrl+wheel steps through a uinput device. install.sh builds it with gcc.

## Screenshots

Files: `bin/screen-text`, `bin/pick-color`.

`Print` opens Flameshot, `Shift+Super+S` copies a region with xfce4-screenshooter and `Alt+Print`
captures the active window. picom keeps shadows, corners, blur, dimming and animations off both
tools, so their selection overlays show the screen exactly as it is.

- `Shift+Super+T` runs `screen-text`: drag over a piece of the screen and the text in it is in the
  clipboard, for text that cannot be selected (a picture, a video frame, a dialog). The region
  comes from xfce4-screenshooter and tesseract reads it. Screen text is too small and often light
  on dark, so the picture is first enlarged three times and inverted when its ground is dark;
  that took a test screen of interface text, code and Polish letters from 87% to 99% right. It
  reads every language tesseract has data for (`tesseract-data-<code>` packages; install.sh
  brings English) and shows the result on screen. Esc cancels.
- `Shift+Super+C` runs `pick-color`: [xcolor](https://github.com/Soft/xcolor) shows a magnifier,
  a click copies the pixel's colour as `#rrggbb` and the on-screen display shows the colour next
  to its code. Esc or a right click cancels.

## Video player

[Celluloid](https://github.com/celluloid-player/celluloid), a GTK 4 window around the mpv engine
(`config/celluloid/`). The window and its buttons are Celluloid's, the playback is mpv's.

- The picture fills the whole window. The header (open, menu, fullscreen, window buttons) and the
  timeline with its chapter marks float over it and show only while the pointer moves; the pointer
  hides with them. The window opens at the size of the video, three quarters of the screen at
  most, drags by the picture, and a double click switches fullscreen. install.sh sets this with
  gsettings in `io.github.celluloid-player.Celluloid`:
  `always-use-floating-controls`, `always-autohide-cursor`, `draggable-video-area-enable`,
  `present-window-on-file-open` and `last-folder-enable`.
- `mpv.conf`: hardware decoding, `deband` against the stripes of low-bitrate video, volume up to
  150% by the keys, `save-position-on-quit` so a file reopens where it was closed, and short text
  in a corner for volume and seeking instead of mpv's bar. The same gsettings point Celluloid at
  this file and at `input.conf` (`mpv-config-file`, `mpv-input-config-file`); its Preferences show
  both under Config Files.
- Subtitles: Polish, then English (`slang`). A file next to the video loads when its name starts
  like the video's, also from a `subs`, `sub`, `subtitles` or `napisy` folder. A file that is not
  UTF-8 is read as Windows-1250, the usual encoding of Polish subtitle files. Text subtitles are
  set in Inter with a dark outline; styled ones keep their own look.
- Links: Open Location (`Ctrl+L`) plays an address through yt-dlp, up to 1080 lines and without
  AV1, which older graphics cards decode on the processor.
- `input.conf`: the wheel and `Up`/`Down` change the volume by 5, `m` mutes, `Left`/`Right` seek
  5 s, `Space` pauses, `f` switches fullscreen and `Esc` leaves it. A right click opens mpv's own
  menu: playlist, tracks, chapters, and the video, audio and subtitle settings.
- `scripts/speed.lua`: `]` speeds playback up and `[` slows it down in steps of 0.25, between
  0.25x and 4x, and `Backspace` returns to 1x. Each change shows "Speed 1.25×" for a moment, and
  a speed off the grid (1.1, say) snaps to the next step. It is a script because Celluloid binds
  `[` and `]` itself, changing the speed by 10%, and that wins over `input.conf`; the script's
  forced key bindings win over Celluloid's. The pitch of the sound stays put at higher speeds.

install.sh makes Celluloid the default app for every video type its desktop file lists, so `.webm`
stops opening in Firefox, and for the names `.mkv` and `.avi` carry in the current MIME database
(`video/matroska`, `video/vnd.avi`). Audio files stay with the music player the machine already
uses. mpv stays installed: Celluloid plays through its library and `lock-saver` runs it.

Until 2026-12-12 this was mpv itself with the uosc interface. install.sh no longer writes to
`~/.config/mpv/`; what an earlier run left there still shapes a bare `mpv` and can be deleted.

## Login and boot

- The LightDM GTK greeter with the blurred wallpaper (`system/lightdm-gtk-greeter.conf`,
  `system/login-bg.png`).
- With `--boot`: the `tokyo-night-radek` GRUB theme and Plymouth's `bgrt` splash.

## Extras

- `bin/handy-mono-tray` unpacks the Handy dictation AppImage with a white tray icon. install.sh
  replaces Handy's own autostart entry with one that runs `AppRun`, because Handy rewrites its
  entry to a binary that crashes outside it. When [Dicto](https://github.com/Dotims/dicto), the
  fork of Handy, is in `~/Applications/Dicto.AppImage`, Handy gets no autostart entry at all:
  the numpad dictation keys signal Dicto.
- `Super+A` runs an `airpods` command from [PodPilot](https://github.com/Dotims/podpilot), which
  this repository does not install.
