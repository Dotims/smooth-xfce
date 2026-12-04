# Development

How to change the desktop, test a change without risking the session you work in, and keep the
repository and these docs in step.

## The loop

1. Change the live file (`~/.config/...`, `~/.local/bin/...`, `~/.local/share/desktop-look/...`),
   or edit it in `files/` and copy it to its live place.
2. Reload the part you changed (table below) and try it.
3. When you edited the live file, run `./snapshot.sh`. Either way, read `git diff` and keep only
   what belongs to the change.
4. Commit on a branch, then merge it into `main`.
5. Update the docs in the same change, see [Keeping the docs current](#keeping-the-docs-current).

## Reloading each part

| Part | How to reload |
| --- | --- |
| picom | `pkill -USR1 -x picom` re-reads the config in the same process |
| The panel, and gtk.css for the panel | `xfce4-panel -r` |
| gtk.css for other apps | restart the app |
| Quick settings, calendar, and what the quick settings daemon hosts (status button, on-screen display, sound, warnings, panel guard) | `pkill -f '^python3 [^ ]*desktop-look/(calendar_popup\|quick_settings).py'`, then `quick-settings --daemon` and `calendar-popup --daemon` |
| genmon scripts (`now-playing`, `status-icons`) | picked up on their next run, within 2 s |
| Ghostty | `Ctrl+Shift+,` reloads its config |
| rofi, Starship, the cheat sheet | the next launch reads the new file |
| skippy-xd | `pkill -x skippy-xd`, then `skippy --start-daemon` |
| xfconf values | they apply at once |
| Lock screen | the next lock runs the new `lockscreen.py` |

Always anchor `pkill -f` patterns. An unanchored one also matches the shell that runs it.

## Testing without touching your session

A broken lock screen can lock you out, and a bad compositor or panel change can leave the desktop
unusable. Try such changes on a hidden X server first.

- Start `Xvfb :57 -screen 0 1920x1080x24` (any free display number) and set `DISPLAY=:57` before
  launching anything.
- Give the test session its own `XDG_RUNTIME_DIR` (a fresh directory with mode 700), plus copies of
  `XDG_CONFIG_HOME` and `XDG_CACHE_HOME` if it writes settings. Set them before
  `dbus-run-session`: services the bus starts on demand only inherit the bus's environment.
- Unset `SESSION_MANAGER`, or your real xfce4-session adopts the test's xfwm4 and keeps restarting
  it.
- Afterwards check that `/run/user/$UID/at-spi/bus_0` still exists. A test bus that shared your
  runtime directory can delete it, and GTK apps started later crash in the accessibility bridge;
  [troubleshooting.md](troubleshooting.md#gtk-apps-crash-after-a-test-session) has the repair.
- A picom started on the test display shows up in `pgrep -x picom` next to yours. Before
  signalling one, check its `/proc/<pid>/environ` for the right `DISPLAY`.
- The test session has no sound server. `PULSE_SERVER=unix:/run/user/$UID/pulse/native` lets
  `pactl` in it reach the real one. Only read through it: a volume change there is a volume change
  in your headphones.
- A panel started on the test display stays invisible, and starts no plugins, while its
  `output-name` names a monitor that display lacks. Set it to the test screen's output, which
  `xrandr` calls `screen`.
- Record the test display with
  `ffmpeg -nostdin -f x11grab -framerate 60 -video_size 1920x1080 -i :57 ...`. Without `-nostdin`,
  an ffmpeg running in the background corrupts the file.

### Testing animations

Under Xvfb's software GL, apps paint late, so a 0.2 s animation can be over before the window has
any content. Test in slow motion instead, with a copy of the config whose durations and delays are
six times longer:

```sh
python3 - <<'EOF'
import re, pathlib
src = pathlib.Path.home() / '.config/picom/picom.conf'
slow = re.sub(r'\b(duration|delay)(\s*=\s*)([0-9.]+)',
              lambda m: f'{m[1]}{m[2]}{float(m[3]) * 6:g}', src.read_text())
pathlib.Path('/tmp/picom-slow.conf').write_text(slow)
EOF
DISPLAY=:57 picom --config /tmp/picom-slow.conf --log-file /tmp/picom-test.log &
```

Record a window opening and closing, then lay the frames out as one image:

```sh
ffmpeg -nostdin -f x11grab -framerate 60 -video_size 1920x1080 -i :57 -t 5 \
  -c:v libx264rgb -crf 0 -preset ultrafast open-close.mkv
ffmpeg -i open-close.mkv -vf "fps=10,scale=320:-1,tile=8x4" -frames:v 1 sheet.png
```

`--log-level debug` makes picom log which animation starts for which window. That is how the
Ghostty problem showed up: its open animation started, and Ghostty's own resize 170 ms later cut
it off.

To check that a rule matches at all, give a test window the class you are after
(`xterm -class flameshot`) and look at what the rule changes, such as the corners or the shadow.

## Conventions

- Everything in the repository is in English: interface text, comments, commit messages, docs.
  Only the calendar can switch to Polish.
- Comments are one line and say why, not what. Longer reasoning goes into the commit message.
- Commit messages have a short imperative subject and a body of bullet points: what changed, and
  why when it is not obvious.
- Home paths in `files/` are written as `@HOME@`.
- No private data in the repository: no secret calendar addresses, Wi-Fi names, real calendar
  events or personal files in screenshots. snapshot.sh already strips the panel's caches.
- Scripts are bash or POSIX sh, the larger programs Python 3 with PyGObject. Compiled binaries
  stay out of git; install.sh builds `pinch-zoom` from source.

## Keeping the docs current

Every change updates the page that describes it, in the same commit or on the same branch:

| Change | Update |
| --- | --- |
| A new or changed feature | its section in [components.md](components.md), and the README's "What's inside" when users see it |
| A new file, script, process or state file | [architecture.md](architecture.md), and the lists in `snapshot.sh` |
| Window motion or another animation | [animations.md](animations.md) |
| A bug with a cause worth remembering | [troubleshooting.md](troubleshooting.md) |
| A new shortcut | the README's shortcut table and the `SECTIONS` list in `share/cheatsheet.py` |
| Anything worth a line in the history | [CHANGELOG.md](../CHANGELOG.md) |
