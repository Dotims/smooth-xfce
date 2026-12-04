# Animations

Window motion comes from picom 13's animation scripts, all in the `rules` list at the end of
`files/config/picom/picom.conf`. The smaller effects inside the panel, popups and lock screen are
GTK CSS or Cairo and are listed at the [end](#other-motion).

## What moves and how

| Windows | Open | Close |
| --- | --- | --- |
| Apps and dialogs | grow from 86% out of their lower part while rising 26 px, with a slight overshoot (0.32 s) | shrink to 88% and sink 16 px while fading (0.17 s) |
| Folders and file pickers | unfold downwards from the title bar, from half height, with a small bounce (0.3 s) | fold back up into the title bar (0.17 s) |
| Terminals | switch on like an old CRT: a short dash widens into a 6 px line, the line opens to the full window with an overshoot, and a cyan glow in the shadow fades out (0.42 s) | switch off: collapse into a line, shrink the line to a dot, fade (0.22 s) |
| Panel popups: app menu, quick settings, calendar, the dock's window list | rise 12 px out of the bar from 96% (0.2 s) | sink 8 px back into it while fading (0.12 s) |
| Minimise, restore, workspace switch | zoom from 95% (0.18 s) | zoom to 95% (0.14 s) |
| Alt+Tab switcher, Super+Tab overview | zoom from 90% (0.2 s) | zoom to 92% (0.15 s) |
| Drop-down terminal | short fade (0.1 s); xfce4-terminal slides it in itself | fade (0.08 s) |
| Launcher (rofi) | zoom from 96% (0.13 s) | zoom to 98% (0.09 s) |
| Notifications | slide in (0.18 s) | shrink to 96% (0.14 s) |
| On-screen display (volume, workspace name) | fade (0.08 s) | fade (0.2 s) |
| Screenshot tools | none | none |

Terminals and file managers are recognised by their window class:

- Terminals: Ghostty, xfce4-terminal, kitty, Alacritty, xterm, uxterm, urxvt, WezTerm, Terminator,
  Tilix, Konsole, GNOME Terminal, GNOME Console and st.
- File managers: Thunar, Nautilus, Nemo, PCManFM (GTK and Qt), Caja and Dolphin, plus GTK's file
  chooser dialog (matched by its role).

To add another one, read its class with `xprop WM_CLASS` (picom's `class_g` is the second string)
and add it, in lower case, to the regular expression in the matching rule.

Only the main windows get these effects: terminals of type `normal`, file managers of type `normal`
or `dialog`. An app's menus and tooltips share its class, so without the type check a terminal's
right-click menu would switch on like a CRT. They just fade.

The glow is drawn with the shadow, so it only shows where picom draws the shadow. Ghostty draws its
own title bar and shadow (client-side decorations), so it gets the line effect without the glow;
xfce4-terminal and other terminals with a normal frame get both.

## How the rules combine

picom merges the animations of every rule that matches a window, and for each trigger the last
matching rule that defines it wins. The rules are ordered with that in mind:

1. Every `normal` and `dialog` window gets the app scripts for `open`, `close`, `show` and `hide`.
2. File manager windows and file choosers replace `open` and `close`.
3. Terminal windows replace `open` and `close`.
4. The drop-down terminal (role `xfce4-terminal-dropdown`) replaces them again with a fade.
5. The Alt+Tab switcher (class `Xfwm4`) and skippy-xd keep a plain zoom.
6. The panel popups have their own scripts: every `Panel-popup` window (quick settings, calendar)
   and the `menu` and `normal` windows of `Wrapper-2.0` (the app menu, the dock's window list).
   Rofi and notifications have their own too. The on-screen display is a `Panel-popup` window of
   type notification, so a later rule, matched by its role `osd`, replaces both with a fade: a
   held volume key shows it again and again, and anything that moved would jump.
7. The screenshot tools claim all four triggers with a script that does nothing.

So a terminal switches on like a CRT when it opens and still gets the calm app zoom when it is
minimised or restored. Windows that no rule animates, like menus and tooltips, get picom's plain
fade (`fading = true`).

An empty `animations = ()` does not switch animations off. It defines no trigger, so the scripts
from earlier rules stay. A script with triggers but no output variables does: for `open` and
`show` the window appears at once, for `close` and `hide` it is gone at once.

```
animations = ( { triggers = [ "open", "close", "show", "hide" ]; var-none = 0; } );
```

## Anatomy of a script

The app open script:

```
{ triggers = [ "open" ]; suppressions = [ "size", "position" ];
  opacity = { curve = "cubic-bezier(0.2, 0.7, 0.3, 1)"; duration = 0.18;
              start = "window-raw-opacity-before"; end = "window-raw-opacity"; };
  blur-opacity = "opacity"; shadow-opacity = "opacity";
  scale-x = { curve = "cubic-bezier(0.34, 1.4, 0.64, 1)"; duration = 0.32; start = 0.86; end = 1; };
  scale-y = "scale-x"; shadow-scale-x = "scale-x"; shadow-scale-y = "scale-y";
  var-rise = { curve = "cubic-bezier(0.2, 0.8, 0.3, 1)"; duration = 0.32; start = 26; end = 0; };
  offset-x = "(1 - scale-x) / 2 * window-width";
  offset-y = "(1 - scale-y) * 0.7 * window-height + var-rise";
  shadow-offset-x = "offset-x"; shadow-offset-y = "offset-y"; }
```

- `opacity`, `scale-*`, `offset-*`, `blur-opacity` and the `shadow-*` names are output variables:
  picom applies them to the window. `var-rise` is a private helper.
- picom scales a window from its top-left corner, so the offsets choose the point that stays in
  place. `(1 - scale) / 2 * width` keeps the horizontal centre, and `(1 - scale) * f * height`
  keeps the point at fraction `f` of the height. Apps use `f = 0.7` and grow out of their lower
  part, folders use `offset-y = 0` so the title bar stays put, terminals the centre (`f = 0.5`)
  and popups the bottom edge on the panel (`f = 1`).
- The shadow is scaled and moved with the window, or it would stay full size behind a small one.
  `blur-opacity` and `shadow-opacity` follow `opacity` so the frosted background and the shadow
  fade with the window.
- The terminal scripts also animate `shadow-red`, `shadow-green` and `shadow-blue` between Tokyo
  Night cyan (`#7dcfff`) and the normal shadow color, which reads as a glow.

The curves:

| Curve | Feel | Used for |
| --- | --- | --- |
| `cubic-bezier(0.2, 0.7, 0.3, 1)` | quick start, soft stop | fading in |
| `cubic-bezier(0.34, 1.4, 0.64, 1)` | overshoots a few percent, then settles | apps growing |
| `cubic-bezier(0.3, 1.25, 0.6, 1)` | a smaller overshoot | folders unfolding |
| `cubic-bezier(0.3, 1.35, 0.55, 1)` | overshoot | the terminal line opening |
| `cubic-bezier(0.5, 0, 0.9, 0.7)` | slow start, speeding up | everything that closes |

A y value above 1 in a `cubic-bezier` overshoots the end value and comes back, which is what makes
the open animations springy.

## Tuning

- Speed: change the `duration` values. In the terminal scripts, keep `var-span` equal to the end of
  the last phase (its `delay` plus its `duration`).
- Less bounce: lower the second y value of the curve (1.4 to 1.15) or set it to 1.
- Less movement: bring `start` closer to `end`, for example `scale-x` from 0.86 to 0.94 or
  `var-rise` from 26 to 10.
- Check the file, then reload picom without restarting it:

  ```sh
  picom --config ~/.config/picom/picom.conf --diagnostics | grep -i -e error -e "file used"
  pkill -USR1 -x picom
  ```

  When another picom runs on a test display, signal only yours: the one whose
  `/proc/<pid>/environ` has your `DISPLAY`.

How to watch an animation frame by frame is in
[development.md](development.md#testing-animations).

## picom quirks worth knowing

All of these hold for picom 13 and came up while building the animations.

- **An animation lasts as long as its longest `duration`; delays do not count.** A phase with
  `delay = 0.08; duration = 0.24` should end at 0.32 s, but when the longest duration in the script
  is 0.24 s, picom stops the whole animation there. The terminal scripts add
  `var-span = { duration = <total>; start = 0; end = 1; }` so every phase gets to finish.
- **A window that resizes itself right after it appears cancels its own open animation.** Ghostty
  does this about 170 ms after mapping, and the `size` trigger cuts the `open` animation off.
  Every open script here sets `suppressions = [ "size", "position" ]`.
- **xfwm4 reports minimise, restore and workspace switches all as `hide` and `show`.** picom cannot
  tell them apart, so a showy minimise would also play for every window on each workspace switch.
  That is why `show` and `hide` stay short and calm.
- **An empty animation list changes nothing** (see [above](#how-the-rules-combine)).
- **Menus and tooltips share their app's class.** A rule that only checks `class_g` also animates
  the app's right-click menu and tooltips, so the class rules here check `window_type` too.
- **xterm closes with the plain app animation.** It destroys its window outright, and picom no
  longer sees its class when `close` starts. Ghostty and xfce4-terminal keep the CRT close.
- **picom cannot animate dimming.** Inactive windows are not dimmed, or every focus change would
  jump.
- **Name private variables `var-…`.** picom keeps `var-`, `tmp-`, `user-` and single-letter
  prefixes like `v-` free of output variables, so a future picom version cannot give them a
  meaning.
- **Write a minus with spaces around it.** `window-width - 10` subtracts, while `window-width-10`
  reads as one name.
- **Case-insensitive matching operators put the `?` before the `=`:** `~?=`, `*?=`, `^?=`, `%?=`,
  `?=`. `~=?` is an error.
- **picom draws animations on Xvfb too**, with software GL, which makes testing them on a hidden
  display possible.

## Other motion

| Where | Effect | Defined in |
| --- | --- | --- |
| Dock icons | grow to 114% and lift 2 px on hover (180 ms, slight overshoot), dip to 90% on click (70 ms) | `gtk.css` |
| Arch menu button | dips to 80% on click | `gtk.css` |
| Panel buttons | the hover fill fades in and out (140 to 160 ms) | `gtk.css` |
| Now playing | a new track fades in (380 ms) and its cover pops from 60% (420 ms); pause shrinks the cover to 82% and dims everything to half | CSS printed by `bin/now-playing` |
| Quick settings | lists slide open in 150 ms and the window follows on every frame | `quick_settings.py`, `popup.py` |
| On-screen display | the volume bar eases to each new level in about 0.1 s and can be redirected mid-way, so a held key reads as one motion | `osd.py` |
| Lock screen | a wrong password shakes the pill for 0.45 s | `lockscreen.py` |
| Super+Tab | skippy-xd animates for 180 ms at 120 fps | `skippy-xd.rc` |
| Drop-down terminal | slides in over 140 ms | xfconf `xfce4-terminal` `/dropdown-animation-time` |

GTK3 animates icons through `-gtk-icon-transform`, which changes neither the layout nor the
button's size, so a growing dock icon never pushes its neighbours.
