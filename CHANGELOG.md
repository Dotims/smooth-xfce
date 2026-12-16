# Changelog

Notable changes, newest first, by the date they landed on `main`.

## 2026-12-16

- The desktop's shortcuts and screenshot settings are the same on every machine: the numpad keys
  for dictation, mute and deafen, Flameshot's thicker pen and saving to Downloads.
- `snapshot.sh` no longer overwrites what belongs to another machine or changes files for nothing.
  On a desktop it keeps the laptop's touchpad files, on a machine with two monitors it writes the
  one-panel layout back, and the theme archives come out byte for byte the same when the themes
  did not change ([architecture](docs/architecture.md#snapshotsh)).
- With Dicto installed, Handy no longer starts at login, so only one app answers the dictation keys
  ([components](docs/components.md#extras)).

## 2026-12-13

- Celluloid can change the playback speed. `]` and `[` step it by 0.25 between 0.25x and 4x,
  `Backspace` returns to 1x, and the sound keeps its pitch
  ([components](docs/components.md#video-player)).

## 2026-12-12

- Thunar's list no longer scrolls sideways. Its columns keep set widths instead of growing to the
  widest name and file type ever shown
  ([troubleshooting](docs/troubleshooting.md#thunars-list-scrolls-sideways-or-a-column-is-far-too-wide)).
- Open and Save dialogs are easier to find your way in. They wear Thunar's colors, the folder
  buttons read as a path with slashes, a dialog opens in the current folder instead of the Recent
  list, folders come first, and the side pane holds shortcuts shared with Thunar, whose own side
  pane is back on ([components](docs/components.md#files-icons-and-fonts)).
- A busy terminal no longer flashes its previous frame on an NVIDIA desktop. picom repainted only
  the changed part of the screen, and every other frame showed the window as it was before its
  last change; install.sh turns `use-damage` off there
  ([troubleshooting](docs/troubleshooting.md#a-busy-terminal-flashes-its-previous-frame-nvidia)).
- Celluloid replaces mpv with uosc as the video player. The picture fills the whole window, the
  header and the timeline float over it, and the mpv options that mattered (subtitles, reopening
  where a file was closed, links, volume keys) moved to `~/.config/celluloid/`. install.sh makes it
  the default for video only, audio keeps the player the machine has, and `~/.config/mpv/` is no
  longer written ([components](docs/components.md#video-player)).
- A window dragged from one monitor to the other is no longer tiled for a moment at the edge they
  share, which left Ghostty cut off until the button was released. Dragging to a screen edge no
  longer tiles; the keys do
  ([troubleshooting](docs/troubleshooting.md#a-window-dragged-to-the-other-monitor-is-cut-off)).

## 2026-12-08

- The status button shows a moon while the night light is on, so its switch is easy to find
  ([components](docs/components.md#status-button-and-quick-settings)).

## 2026-12-04

- The status button and now playing come back by themselves when xfce4-panel drops them from its
  config; `panel-heal` does one repair by hand ([components](docs/components.md#panel-guard)).
- The volume keys show a bar low on the screen, drawn by the quick settings daemon, in place of a
  notification. Workspace names and "Copied" use the same label
  ([components](docs/components.md#notifications-and-on-screen-labels)).
- The status button shows headphones or a display when the sound goes there, and a warning mark
  while memory, `/tmp` or a disk is about to run out; a notification names the biggest users
  ([components](docs/components.md#warnings)).
- The sound moves to a Bluetooth speaker or headphones when they connect and back when they leave.
  `Super+O` picks the output in the launcher ([components](docs/components.md#sound)).
- Quick settings restores the night light warmth at login.
- `Shift+Super+T` copies the text in a dragged piece of the screen, `Shift+Super+C` picks a colour
  and `Shift+Super+Left` and `Right` send the window to the other monitor
  ([components](docs/components.md#screenshots)).
- mpv times frames by the monitor's refresh, loads Polish and English subtitles next to the file,
  reads Windows-1250 subtitle files and plays links up to 1080 lines
  ([components](docs/components.md#video-player)).
- install.sh sets the default apps: Ristretto for pictures, Mousepad for text, an installed code
  editor for source files ([components](docs/components.md#files-icons-and-fonts)).
- The panel of a second monitor shows the next calendar event where the main panel shows the
  track, with how soon it starts ([components](docs/components.md#next-event)).
- The terminal searches the history with fzf on `Ctrl+R`, puts a file on the line with `Ctrl+T`
  and goes into a folder with `Alt+C`. `z` jumps to a folder you use often, `ll`, `la` and `lt`
  list with eza, bat colours man pages and the history keeps 100 000 commands
  ([components](docs/components.md#terminal)).
- Thunar shows the Trash, USB drives and phones, mounts a drive when it is plugged in and draws
  thumbnails for videos ([components](docs/components.md#files-icons-and-fonts)).
- install.sh enables `paccache.timer`, which trims pacman's package cache every week to the last
  three versions of each package ([architecture](docs/architecture.md#installsh)).
- Troubleshooting explains a status button that drops out of the panel and how to put it back
  ([troubleshooting](docs/troubleshooting.md#the-status-button-is-gone)).

## 2026-12-02

- mpv is the video and audio player, with the uosc controls in Tokyo Night colors, frame previews
  over the timeline and volume on the mouse wheel, the arrow keys and a slider
  ([components](docs/components.md#video-player)).

## 2026-12-01

- The quick settings mixer shows a virtual sink marked with `desktop-look.app` as an app row of its
  own and keeps it out of the output picker, so an app's call and notification sounds can have
  separate sliders ([components](docs/components.md#status-button-and-quick-settings)).
- install.sh builds the WhiteSur-Night icon overlay also when WhiteSur comes from a package in
  `/usr/share/icons`; before, that machine was left with a missing icon theme.

## 2026-11-29

- The clipboard history (`Super+V`) records again after login. clipmenud started before the X
  session passed it `DISPLAY`, and systemd gave up on it after three seconds.
- Window animations made for each kind of window: apps grow out of their lower part with a small
  spring, folders unfold from the title bar, terminals switch on and off like an old CRT, and panel
  popups rise out of the bar ([animations](docs/animations.md)).
- Screenshot tools really get no animations now; the old empty rule had kept the app animations.
- snapshot.sh keeps the lock command and Thunar's hidden menubar in `settings.txt`.
- Docs: architecture, components, animations, development and troubleshooting pages in `docs/`,
  and this changelog.
- picom keeps shadow and blur off the Openbar island, where picom 13 left rings of old shadows.
- A new README demo and screenshots.

## 2026-11-28

- The Spotify cover next to the title and artist in the panel. The slot keeps one width, so the
  dock never moves; a new track fades in, and pausing shrinks and dims the cover.

## 2026-11-27

- skippy-xd animates at 120 fps; the monitor stays at 119.88 Hz after 165 Hz made it glitch.
- The dock's window list in the panel's glass with rounded rows. The lock screen unlocks without
  Enter once it knows the password, and the dots show from the first key.
- Chrome gets picom's corners and shadow, title bars keep three buttons, Thunar hides its menubar,
  WhiteSur-Night brings colored folders to small sizes, Alt+Tab shows icons on a glass card, and
  the lock screen shows the playing track over a darkened background.

## 2026-11-26

- The panel floats above the screen edge with the dock in the middle.
- Dock icons grow on hover, and windows, the app menu and rofi got their first open and close
  animations.
- WhiteSur icons, and fonts that the generic families actually point to.
- Google Calendar events in the clock popup.
- A snowy forest wallpaper, with matching lock and login backgrounds.
- Ghostty is the terminal, with tabs in the title bar.
- The NVIDIA composition pipeline, so dragged tabs keep up with the mouse.
- snapshot.sh runs on a machine without the laptop-only files.

## 2026-11-09

- The lock prompt on every monitor xsecurelock covers.
- The desktop speaks English; the calendar keeps an EN/PL switch.
- Popups stay pinned above the panel, and quick settings has a per-app volume mixer.

## 2026-10-26

- The docks on all monitors share the running windows.

## 2026-10-20

- xflock4 opens the lock screen, Super+Tab works again, the panel has square ends, and inactive
  windows are no longer dimmed.
- A more opaque panel, a bolder track title, and plugins share the bar's background.

## 2026-10-19

- Smooth pinch zoom in Chrome, a screen-off button, and a status button and hidden tray icons that
  survive login.
- Support for desktops: Ethernet, several monitors, no touchpad.
- install.sh starts the Super+Tab daemon.

## 2026-10-18

- The first version: Tokyo Night theme, panel, launcher, calendar, shortcuts, gestures and lock
  screen, restorable with install.sh.
- The lock screen's clock and password field, quick settings with the one-image status button,
  fastfetch and btop, and the README demo.
- Renamed to Smooth XFCE.
