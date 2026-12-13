<div align="center">

# Smooth XFCE

**A smooth, glassy XFCE desktop for Arch Linux, restorable with one script.** Blurred and
rounded windows with animations, a Spotlight-style launcher, quick settings, gestures and a lock
screen, all in the Tokyo Night palette.

<img src="docs/demo.gif" alt="Tour: launcher, Ghostty with fastfetch, dock thumbnails, Alt+Tab, window overview, quick settings, calendar, the Spotify cover, the shortcut sheet and the lock screen">

| Desktop | Quick settings |
| :---: | :---: |
| <img src="docs/desktop.jpg" alt="XFCE desktop with fastfetch in Ghostty, Thunar and the floating panel"> | <img src="docs/quick-settings.jpg" alt="Quick settings popup above the status button"> |
| **Calendar** | **Lock screen** |
| <img src="docs/calendar.jpg" alt="Calendar popup with the agenda above the clock"> | <img src="docs/lock.jpg" alt="Lock screen with a live clock, the playing track and a password field"> |

</div>

## What's inside

- **Windows**: Qogir GTK theme recolored to the terminal navy, WhiteSur icons (one rounded-square
  style in the dock, colored folders even in list view), matching window frames, picom with
  blur, shadows and rounded corners. Each kind of window opens and closes its own way: apps
  spring up out of their lower part, folders unfold from the title bar, terminals switch on and
  off like an old CRT and panel popups rise out of the bar. On an NVIDIA desktop the driver's
  composition pipeline is on, so a dragged browser tab keeps up with the mouse.
- **Panel**: a rounded glass bar floating above the screen edge. The dock sits in the middle with
  the Arch menu button and dot indicators (hovering a running app shows its windows as thumbnails),
  the Spotify cover, title and artist on the left (click pauses; the cover shrinks and dims), the
  tray, one status button for Wi-Fi, Bluetooth, sound and battery and the clock on the right. The
  button comes back by itself if the panel ever drops it.
- **Quick settings**: click the status button. Tiles for Wi-Fi, Bluetooth, do not disturb and
  night light, network and device lists, sliders for volume (with the output picker and a per-app
  mixer), warmth and brightness, plus buttons for settings, lock, screen off and power. Volume keys
  show a bar low on the screen. The sound moves to a Bluetooth speaker or headphones when they
  connect, and the button shows where it goes. A warning comes up before memory, `/tmp` or the disk
  runs out.
- **Calendar**: click the clock. Weeks start on Monday, Polish public holidays are red and the next
  day off sits at the bottom. EN/PL in the corner (or the L key) switches its language. With Google
  calendars connected, days with events get a dot, the agenda lists today (or the day you click)
  and what is coming up, and clicking an event opens that day in Google Calendar. A second
  monitor's panel shows the next event and how soon it starts.
- **Lock screen**: a live clock, the Spotify track and a password field with dots on every
  monitor, drawn by a small [xsecurelock](https://github.com/google/xsecurelock) module. PAM still
  checks the password, and any error in the module switches back to the stock prompt. After one
  unlock with Enter it keeps the password's length and an scrypt digest (`~/.local/state`, 600), so
  the right password unlocks as soon as it is typed and a wrong one never counts as a PAM attempt.
- **Launcher**: rofi in a Spotlight style with tabs for apps, windows, files, a calculator and emoji.
- **Terminal**: Ghostty in Tokyo Night with JetBrains Mono. Tabs sit in the title bar with a + button
  and open in the current folder. A Starship prompt, fastfetch and btop use the same colors, and the
  drop-down terminal stays xfce4-terminal. `Ctrl+R` searches 100 000 commands of history as you
  type, `z` jumps to a folder you use often and `ll` lists with icons and git state.
- **Video player**: [Celluloid](https://github.com/celluloid-player/celluloid) opens every video
  file. The picture fills the whole window, and the header and the timeline float over it only
  while the pointer moves. It plays through mpv: the mouse wheel and the arrow keys change the
  volume (up to 150%), `]` and `[` change the speed in steps of 0.25, a file opens where it was
  closed, Polish and English subtitles next to the file load by themselves and links play through
  yt-dlp.
- **Tools**: copy the text out of any piece of the screen, pick a colour from it, send a window to
  the other monitor. Pictures open in an image viewer, text in an editor and code in the code
  editor, where each used to land in whichever browser claimed the format. Thunar shows the Trash,
  USB drives and phones, mounts a drive when it is plugged in and draws thumbnails for videos.
  Open and Save dialogs match it, show the folder as a path and share its shortcuts.
- **Login and boot**: LightDM greeter, GRUB theme and Plymouth splash.

## Shortcuts

| Keys | Action |
| --- | --- |
| `Super+Space` | Launcher |
| `Super+Tab` | All windows at once (skippy-xd) |
| `Super+1` `2` `3` | Workspaces, add `Shift` to move the window |
| `Super+U` `I` `J` `K` | Window to a screen corner |
| `Super+Shift+←` `→` | Window to the other monitor |
| `Super+G` | Arrange every window in a grid |
| `Super+V` | Clipboard history |
| `Super+O` | Pick the sound output |
| `Super+Shift+T` / `Super+Shift+C` | Copy the text in an area of the screen / pick a colour |
| `Super+;` / `Super+C` | Emoji / calculator |
| `Super+T` / `Ctrl+Shift+T` | Terminal / new tab in it |
| `` Super+` `` | Drop-down terminal |
| `Super+L` / `Super+Esc` | Lock / power menu |
| `Super+/` | Cheat sheet with everything above |

Touchpad: three fingers up shows all windows, down shows the desktop. Four fingers left or right
switches workspaces.

## Install

Arch Linux with XFCE 4.20. The script installs the packages, backs up your current config to
`~/.config/desktop-look-backup-*` and then applies everything.

```sh
git clone https://github.com/Dotims/smooth-xfce.git
cd smooth-xfce
./install.sh            # theme, panel style, launcher, shortcuts, lock screen
./install.sh --panel    # also replace the whole panel layout (status button, calendar)
./install.sh --boot     # also install the GRUB theme and Plymouth splash
```

From the AUR: `bibata-cursor-theme-bin` for the cursor and `skippy-xd-git` for `Super+Tab`.
Log out and back in once afterwards. Everything is in English; only the calendar can switch to Polish.

On a desktop (no battery) the script skips the touchpad gestures and the brightness slider, quick
settings shows an Ethernet tile when there is no Wi-Fi, and `--panel` adds a menu, dock and clock
on every extra monitor, with the next calendar event where the main panel shows the track.

Google Calendar: in its settings open a calendar, copy *Secret address in iCal format* and put it in
`~/.config/desktop-look/google-calendars.json` as `[{"url": "...", "account": "you@gmail.com"}]`,
one entry per calendar (`chmod 600`, the address gives read access). Add `"routine": true` to a
timetable: its events still show in the day's agenda but get no dots.

After changing something on the desktop, `./snapshot.sh` copies the current look back into `files/`.

## Docs

- [Architecture](docs/architecture.md): the repository layout, what install.sh and snapshot.sh
  do, what runs in a session and where state lives
- [Components](docs/components.md): how the panel, quick settings, calendar, lock screen and the
  rest work inside
- [Animations](docs/animations.md): every window animation, how to tune them, picom's quirks
- [Development](docs/development.md): changing the desktop, testing safely, conventions
- [Troubleshooting](docs/troubleshooting.md): known problems and their fixes
- [Changelog](CHANGELOG.md)

## Credits

[Tokyo Night](https://github.com/tokyo-night/tokyo-night-vscode-theme) palette (MIT),
[Qogir](https://github.com/vinceliuice/Qogir-theme) theme (GPL-3.0, the recolored copy in
`files/themes` keeps that license), [tokyo-night-grub](https://github.com/mino29/tokyo-night-grub)
(MIT), [WhiteSur](https://github.com/vinceliuice/WhiteSur-icon-theme) icons (GPL-3.0),
wallpapers from [dharmx/walls](https://github.com/dharmx/walls).

AirPods in the tray come from my other project, [PodPilot](https://github.com/Dotims/podpilot).

## License

Scripts and configs are [MIT](LICENSE). Bundled themes keep their own licenses.
