# Architecture

Smooth XFCE is one XFCE desktop kept as files. `files/` holds every config, script and theme that
makes up the look, `install.sh` copies them onto a machine and `snapshot.sh` copies the running
desktop back into `files/`. Nothing runs from the repository itself: after an install the desktop
only uses the copies in your home directory.

The other pages:

- [Components](components.md): what each part does and how it works inside
- [Animations](animations.md): window motion in picom and the smaller GTK effects
- [Development](development.md): changing the desktop, testing safely, conventions
- [Troubleshooting](troubleshooting.md): known problems and their fixes

## Repository layout

| Path | Contents | Installed to |
| --- | --- | --- |
| `install.sh` | applies everything, see [below](#installsh) | |
| `snapshot.sh` | copies the running desktop back into `files/`, see [below](#snapshotsh) | |
| `files/config/` | picom, rofi, Ghostty, GTK CSS, skippy-xd, touchegg, fontconfig, Starship, fastfetch, btop, Flameshot, Celluloid, autostart entries | `~/.config/` |
| `files/bin/` | the commands that the panel, shortcuts and autostart entries run | `~/.local/bin/` |
| `files/share/` | the Python programs (popups, lock screen, status button, cover art, cheat sheet, OSD), `pinch-zoom.c`, the Ghostty helper | `~/.local/share/desktop-look/` |
| `files/libexec/xsecurelock/` | the lock screen's saver and auth modules | `~/.local/libexec/xsecurelock/` |
| `files/xfconf/settings.txt` | XFCE settings, one property per line | xfconf |
| `files/xfconf/xfce4-panel.xml` | the whole panel layout, applied only with `--panel` | xfconf |
| `files/themes/` | Qogir-Dark and Qogir-Dark-Night (GTK, xfwm4), Night-Glass (notifications), the cursor choice | `~/.themes/`, `~/.icons/default/` |
| `files/icons/` | the Arch menu button | `~/.local/share/icons/` |
| `files/wallpapers/` | wallpapers | `~/Pictures/Wallpapers/` |
| `files/system/` | LightDM greeter config and background, GRUB theme, NVIDIA X config | `/etc`, `/usr/share`, `/boot` |
| `docs/` | these pages and the README images | |

Home paths are stored as `@HOME@` in `files/`; install.sh writes the real one back.

## install.sh

`./install.sh [--panel] [--boot]` on Arch Linux with XFCE 4.20. In order, it:

1. Renders a temporary copy of `files/` with your home path and looks for a battery to tell a
   laptop from a desktop.
2. Installs the packages with pacman, among them the terminal tools (fzf, zoxide, eza, bat, fd,
   man-db) and gvfs, gvfs-mtp and ffmpegthumbnailer for Thunar (touchegg and brightnessctl only on
   a laptop).
3. Backs up every file it is about to replace, plus dumps of the xfconf channels it changes and
   `mimeapps.list`, to `~/.config/desktop-look-backup-<date>`.
4. Copies the files into place, makes Ghostty XFCE's terminal, builds `pinch-zoom` on a laptop,
   hides other autostart entries that start picom, clones the Qogir and WhiteSur icon themes from
   GitHub when they are missing, builds the WhiteSur-Night overlay (over WhiteSur-dark in
   `~/.local/share/icons` or `/usr/share/icons`) and adds Starship and a line that sources
   `shell.bash` to `~/.bashrc`. Sets Celluloid's window options with gsettings and makes it the
   default app for video, Ristretto for pictures, Mousepad for text and an installed code editor
   for source files. Makes file dialogs open in the current folder with folders first, writes the
   side pane shortcuts when there are none and restarts xdg-desktop-portal-gtk so Chrome's dialog
   gets the new style.
5. Applies `files/xfconf/settings.txt`, creating missing properties with a guessed type, sets the
   column widths of Thunar's list and the wallpaper on every monitor and workspace.
6. Sets three workspaces (Work, Study, Personal) and enables touchegg on a laptop, the clipmenud
   user service and `paccache.timer`, which trims pacman's package cache every week to the last
   three versions of each package.
7. Installs the LightDM greeter config and background (sudo) and renders the lock background.
8. On an NVIDIA desktop installs `30-nvidia.conf`, switches the composition pipeline on at once
   and turns picom's partial repaints off (`use-damage`).
9. Removes xfwm4's own `Super+Tab` binding so the overview shortcut wins.
10. With `--boot`: installs the GRUB theme and the Plymouth splash, then rebuilds the initramfs
    (after copying the current one to the fallback image) and the GRUB config.
11. With `--panel`: replaces the panel layout and adds panels for extra monitors. Without it, it
    only restarts the panel.
12. Restarts picom, the popup daemons, nm-applet, blueman, the skippy-xd daemon and Flameshot.
13. Sets up Handy (a dictation app) when `~/Applications/Handy.AppImage` exists.

`--panel` is only read as the first argument, so combine the flags as `./install.sh --panel --boot`.
Log out and back in once afterwards so every app picks up the fonts, cursor and Thunar style.

## snapshot.sh

`./snapshot.sh` rebuilds `files/` from the running desktop. Before relying on it:

- It empties `files/` and copies every listed file again. A file missing from its lists disappears
  from the repository, so add new configs and scripts to the lists in the script.
- A listed config this machine lacks (a laptop-only file on a desktop) keeps the copy from the last
  commit. The touchpad files (`touchegg.conf`, the pinch-zoom autostart) always keep it on a
  machine without a battery, so a stale copy on the desktop never replaces the laptop's.
- On a machine with more than one monitor the panel layout is turned back into the one-panel
  layout `install.sh --panel` starts from: the extra panels and their plugins are dropped and the
  main panel loses its monitor name. If nothing else changed, the committed file stays as it is.
- The theme archives are built the same way every time (sorted names, fixed owner and dates), so
  an unchanged theme gives no binary diff.
- The dock's pinned list loses `claude-browser`, which a private setup repository pins itself.
- `files/xfconf/settings.txt` is written from the property list inside the script. A line added to
  the file by hand is dropped by the next snapshot unless the list has it too.
- The panel layout loses its `known-items`, `known-legacy-items` and `recent` arrays, which hold
  Wi-Fi names and recently used apps.
- Your home path becomes `@HOME@`.
- `use-damage` in `picom.conf` is written back as `true`; install.sh turns it off on an NVIDIA
  desktop.
- Read `git diff` before committing. A snapshot taken on another machine also captures what is
  different there (its own Flameshot settings, for example), which may not belong in the
  repository.

## What runs in a session

| Process | Started by | Job |
| --- | --- | --- |
| picom | autostart (`picom.desktop`) | blur, shadows, rounded corners, window animations |
| xfce4-panel | the XFCE session | the floating bar; two genmon plugins run `now-playing` and `status-icons` every 2 s |
| `quick_settings.py` | autostart, hidden (`quick-settings --daemon`) | the quick settings popup; also draws the status button image and the on-screen display, follows the sound outputs through a `pactl subscribe` child, warns when memory or disk space runs out and guards the panel's plugins |
| `calendar_popup.py` | autostart, hidden (`calendar-popup --daemon`) | the clock popup; syncs Google calendars every 10 minutes and writes the next event for a second monitor's panel |
| skippy-xd | autostart (`skippy --start-daemon`) | the `Super+Tab` overview |
| nm-applet, blueman-applet | autostart through `after-tray` | Wi-Fi password prompts and Bluetooth pairing, hidden in the tray |
| clipmenud | systemd user service | clipboard history for `Super+V` (300 entries, the clipboard selection only); at login it retries until the X session passes it `DISPLAY` |
| touchegg, pinch-zoom | laptops only | touchpad gestures, smooth pinch zoom in Chrome |

Everything else starts on demand from a shortcut or a click: `lock-now`, rofi, `ws`,
`grid-windows`, `cheatsheet`, `volume`, `clipboard-menu`, `osd`, `sound-output`, `panel-heal`,
`screen-text`, `pick-color`.

## How the parts talk to each other

**Status button.** `status_bar.py` runs inside the quick settings daemon. `sound.py` hands it the
level and the kind of output whenever `pactl subscribe` reports a change, `resources.py` the
warnings, and it polls Bluetooth every 6 s and Wi-Fi and the battery every 4 s. It draws the button
as one PNG and writes it, with a tooltip, to `$XDG_RUNTIME_DIR/status-icons/`. The genmon plugin
runs `status-icons` every 2 s, which only prints that file; a click runs `quick-settings`. Drawing
in a long-running process keeps genmon from spawning anything heavy. `status-icons` must never
start the daemon itself: the daemon would inherit genmon's pipes and genmon would wait forever.

**On-screen display.** `volume` and `osd` call `org.freedesktop.Application.ActivateAction` on
`dev.dotims.QuickSettings` with the action `volume`, `mic`, `osd` (one string, the text) or
`color` (one string, `#rrggbb`, from `pick-color`). The
daemon reads the level and shows its ready window, which takes a few milliseconds where starting a
Python program per key press took a fifth of a second. The daemon shows the same label by itself
when the sound moves to another output.

**Sound events.** pactl ignores SIGPIPE, so a `pactl subscribe` would outlive a daemon that was
killed. The daemon starts it under a small shell that waits on a pipe from the daemon; the pipe
closes when the daemon is gone, however it went, and the shell ends pactl.

**Panel guard.** `panel_heal.py` talks to xfconfd over D-Bus without ever starting it, and does
nothing while the panel is not running, so it stays out of the way of `install.sh --panel`, which
stops both on purpose.

**Popups.** `quick-settings` and `calendar-popup` call `org.freedesktop.Application.Activate` on
`dev.dotims.QuickSettings` or `dev.dotims.Calendar` over the session bus, and start the Python
program only when nobody answers. Each program is a `Gtk.Application` that stays running hidden,
so a click opens it at once. Their shared base, `popup.py`, places the card above the panel item
that was clicked, grabs the pointer and keyboard, and closes on Esc or a click outside.

**Now playing.** genmon runs `now-playing` every 2 s, which asks `playerctl -p spotify` for the
track. For a new track `now_playing_art.py` lays out the title and artist with Pango once, and a
detached copy of it fetches and rounds the cover; both land in `~/.cache/desktop-look/now-playing/`.
genmon receives the image, the text and a block of CSS that animates them.

**Lock screen.** `Super+L` runs `xflock4`, which runs xfce4-session's `LockCommand`, set to
`lock-now`. That starts xsecurelock with two modules from `~/.local/libexec/xsecurelock/`:
`saver_glass` draws the idle screen and `auth_glass` the password prompt, both through
`lockscreen.py`. The prompt hands the password to xsecurelock's `authproto_pam`. Any error in the
Python module replaces it with the stock `auth_x11` prompt.

**Compositor.** picom decides per window from its class, type and role. The rules are at the end
of `files/config/picom/picom.conf`, and [animations.md](animations.md) explains the animation part.

## Where state lives

| Path | Written by | Contents |
| --- | --- | --- |
| `~/.config/desktop-look/calendar.json` | calendar | the chosen language |
| `~/.config/desktop-look/google-calendars.json` | you | the secret iCal addresses (mode 600, never commit it) |
| `~/.cache/desktop-look/gcal/` | calendar | the last good copy of each calendar, for offline starts (600) |
| `~/.cache/desktop-look/now-playing/` | now-playing | the laid-out text and rounded cover of each track |
| `~/.cache/lock-bg.png` | `lock-bg-make` | the blurred, darkened wallpaper behind the lock screen |
| `~/.local/state/desktop-look/unlock-key` | lock screen | length, salt and scrypt digest of the last accepted password (600) |
| `~/.local/state/desktop-look/lock-track` | lock screen | the track line the idle screen showed last |
| `$XDG_RUNTIME_DIR/status-icons/` | quick settings daemon | the status button image and tooltip, and the kind of every sound output for `sound-output` |
| `$XDG_RUNTIME_DIR/volume-osd.id` | `volume` | the notification it updates when the daemon is not running |
| `$XDG_RUNTIME_DIR/next-event/` | calendar daemon | the next event as a genmon answer, and the coloured bars it shows (600) |
| `~/.config/night-shift.json` | quick settings | night light on or off, and its temperature |
| `~/.config/desktop-look/no-panel-heal`, `no-bluetooth-follow` | you | empty files that switch off the panel guard and the following of Bluetooth outputs |
| `~/.config/celluloid/watch_later/` | Celluloid | where each closed file stopped, so it reopens there |

## Laptop or desktop

install.sh treats a machine with a battery as a laptop. A laptop gets the touchegg gestures and
`pinch-zoom`. A desktop gets no gestures; there `--panel` adds a smaller panel with the next
calendar event, the menu, dock and clock on every extra monitor, and an NVIDIA card gets the
composition pipeline and whole-screen repaints in picom.

Quick settings decides at runtime: an Ethernet tile when there is no Wi-Fi card, no brightness
slider without a backlight, and the computer name and uptime instead of the battery.
