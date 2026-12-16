#!/usr/bin/env bash
# Restores the desktop look from files/ on Arch + XFCE 4.20.
# Usage: ./install.sh [--panel] [--boot]
#   --panel  also replaces the whole panel layout
#   --boot   also installs the GRUB theme and Plymouth splash (systemd initramfs, GRUB)
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
F="$HERE/files"
command -v pacman >/dev/null && command -v xfconf-query >/dev/null || { echo "needs Arch + XFCE"; exit 1; }
# files/ stores home paths as @HOME@, render them for this user first
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
cp -a "$HERE/files" "$T/" && F="$T/files"
grep -rIl '@HOME@' "$F" | xargs -r sed -i "s|@HOME@|$HOME|g"

# a laptop gets the touchpad gestures and the brightness slider, a desktop a panel per monitor
LAPTOP=; ls /sys/class/power_supply/BAT* >/dev/null 2>&1 && LAPTOP=1

echo "==> packages"
sudo pacman -S --needed --noconfirm picom rofi starship ghostty xsecurelock inter-font \
  ttf-jetbrains-mono-nerd papirus-icon-theme xfce4-docklike-plugin python-pillow xdotool \
  rofi-emoji rofi-calc playerctl wmctrl clipmenu xfce4-genmon-plugin xclip python-gobject python-cairo \
  fastfetch btop redshift network-manager-applet python-icalendar python-recurring-ical-events mpv celluloid \
  yt-dlp ristretto mousepad xfce4-screenshooter tesseract tesseract-data-eng xcolor \
  fzf zoxide eza bat fd man-db man-pages gvfs gvfs-mtp ffmpegthumbnailer pacman-contrib \
  ${LAPTOP:+touchegg brightnessctl}
pacman -Q bibata-cursor-theme-bin >/dev/null 2>&1 || pacman -Q bibata-cursor-theme >/dev/null 2>&1 || \
  echo "!! install bibata-cursor-theme-bin from AUR for the cursor"

echo "==> backup to ~/.config/desktop-look-backup-$(date +%Y%m%d-%H%M%S)"
BK="$HOME/.config/desktop-look-backup-$(date +%Y%m%d-%H%M%S)"; mkdir -p "$BK"
(cd "$F/config" && find . -type f) | while read -r f; do
  [ -e "$HOME/.config/$f" ] && mkdir -p "$BK/$(dirname "$f")" && cp -a "$HOME/.config/$f" "$BK/$f"; done
for c in xfwm4 xsettings xfce4-terminal xfce4-panel xfce4-notifyd xfce4-keyboard-shortcuts; do
  xfconf-query -c "$c" -lv > "$BK/$c.dump" 2>/dev/null; done
[ -e "$HOME/.config/mimeapps.list" ] && cp -a "$HOME/.config/mimeapps.list" "$BK/"

echo "==> files"
cp -a "$F/config/." "$HOME/.config/"
mkdir -p "$HOME/.themes" "$HOME/.icons/default" "$HOME/.local/bin" "$HOME/Pictures/Wallpapers"
tar -C "$HOME/.themes" -xzf "$F/themes/themes.tar.gz"
cp -a "$F/themes/cursor-index.theme" "$HOME/.icons/default/index.theme"
cp -a "$F/bin/." "$HOME/.local/bin/"
# Ghostty is the default terminal, the exo helper opens it in the folder Thunar asks for
mkdir -p "$HOME/.local/share/xfce4/helpers" && cp -a "$F/share/ghostty-helper.desktop" "$HOME/.local/share/xfce4/helpers/ghostty.desktop"
H="$HOME/.config/xfce4/helpers.rc"; touch "$H"
grep -q '^TerminalEmulator=' "$H" && sed -i 's/^TerminalEmulator=.*/TerminalEmulator=ghostty/' "$H" || echo 'TerminalEmulator=ghostty' >> "$H"
cp -a "$F/wallpapers/." "$HOME/Pictures/Wallpapers/"
mkdir -p "$HOME/.local/share/desktop-look" && cp -a "$F/share/." "$HOME/.local/share/desktop-look/"
if [ -n "$LAPTOP" ]; then
  gcc -O2 -o "$HOME/.local/bin/pinch-zoom" "$F/share/pinch-zoom.c" -lX11 -lXi -lm || echo "!! pinch-zoom build failed (needs gcc, libxi)"
else
  rm -f "$HOME/.config/autostart/pinch-zoom.desktop"
fi
# other picom autostarts would start a second compositor
grep -l '^Exec=picom' "$HOME"/.config/autostart/*.desktop 2>/dev/null | grep -v '/picom.desktop$' | \
  xargs -r -d '\n' sed -i '/^Hidden=/d; $a Hidden=true'
mkdir -p "$HOME/.local/share/icons" && cp -a "$F/icons/." "$HOME/.local/share/icons/"
mkdir -p "$HOME/.local/libexec" && cp -a "$F/libexec/." "$HOME/.local/libexec/"
if [ ! -d "$HOME/.icons/Qogir-Dark" ] && [ ! -d /usr/share/icons/Qogir-Dark ]; then
  echo "==> Qogir icons (github)"
  Q=$(mktemp -d) && git clone -q --depth 1 https://github.com/vinceliuice/Qogir-icon-theme "$Q/q" && \
    (cd "$Q/q" && ./install.sh -d "$HOME/.icons" >/dev/null) ; rm -rf "$Q"
fi
# the icon theme in use; Qogir stays for the status bar's symbolic icons
if [ ! -d "$HOME/.local/share/icons/WhiteSur-dark" ] && [ ! -d /usr/share/icons/WhiteSur-dark ]; then
  echo "==> WhiteSur icons (github)"
  Q=$(mktemp -d) && git clone -q --depth 1 https://github.com/vinceliuice/WhiteSur-icon-theme "$Q/w" && \
    (cd "$Q/w" && ./install.sh -d "$HOME/.local/share/icons" >/dev/null) ; rm -rf "$Q"
fi
# WhiteSur-Night = WhiteSur-dark with its colored folders also at 16-24 px (Thunar's list view)
# (WhiteSur-dark is in ~/.local/share/icons when cloned above, in /usr/share/icons from a package)
WS="$HOME/.local/share/icons"; [ -d "$WS/WhiteSur-dark" ] || WS=/usr/share/icons
"$HOME/.local/bin/make-icon-overlay" "$WS" >/dev/null || echo "!! icon overlay failed"
fc-cache -f >/dev/null
grep -q 'starship init bash' "$HOME/.bashrc" 2>/dev/null || echo 'eval "$(starship init bash)"' >> "$HOME/.bashrc"
# one line, so the additions follow the repository and a user's own .bashrc stays theirs
grep -q 'desktop-look/shell.bash' "$HOME/.bashrc" 2>/dev/null || printf '\n%s\n%s\n' \
  '# history search, folder jumps and listings from desktop-look' \
  '[ -f ~/.local/share/desktop-look/shell.bash ] && . ~/.local/share/desktop-look/shell.bash' >> "$HOME/.bashrc"

echo "==> Celluloid: picture across the whole window, mpv options from ~/.config/celluloid, default for video"
C=io.github.celluloid_player.Celluloid.desktop
G="gsettings set io.github.celluloid-player.Celluloid"
# the header and the timeline float over the picture, and the window drags by the picture
for k in always-use-floating-controls always-autohide-cursor draggable-video-area-enable \
  present-window-on-file-open last-folder-enable mpv-config-enable mpv-input-config-enable; do $G $k true; done
$G mpv-config-file "file://$HOME/.config/celluloid/mpv.conf"
$G mpv-input-config-file "file://$HOME/.config/celluloid/input.conf"
# Celluloid's video types plus the current names of mkv and avi; without this webm opens in Firefox
[ -e "/usr/share/applications/$C" ] && { grep '^MimeType=' "/usr/share/applications/$C" | cut -d= -f2 | \
  tr ';' '\n' | grep '^video/'; echo application/x-matroska video/matroska video/vnd.avi; } | \
  xargs -r xdg-mime default "$C"

echo "==> default apps: pictures in the image viewer, text in the editor, code in the code editor"
A=/usr/share/applications
# every type the viewer lists; without this each format opens in whichever browser claimed it
[ -e $A/org.xfce.ristretto.desktop ] && grep '^MimeType=' $A/org.xfce.ristretto.desktop | cut -d= -f2 | \
  tr ';' '\n' | grep . | xargs -r xdg-mime default org.xfce.ristretto.desktop
# plain text and the formats office suites and browsers claim
[ -e $A/org.xfce.mousepad.desktop ] && xdg-mime default org.xfce.mousepad.desktop text/plain \
  text/markdown application/json application/yaml application/toml application/xml text/x-log
# source files; a .ts file counts as a Qt translation and .tsx as a Tiled tileset
for c in com.microsoft.VSCode code code-oss codium; do
  [ -e "$A/$c.desktop" ] || continue
  xdg-mime default "$c.desktop" text/x-python text/javascript application/javascript \
    text/vnd.trolltech.linguist application/x-tiled-tsx text/css text/x-scss text/x-csrc text/x-chdr \
    text/x-c++src text/x-c++hdr text/x-java text/rust text/x-go text/x-kotlin application/x-php \
    application/x-ruby text/x-lua application/sql text/x-shellscript application/x-shellscript
  break
done

echo "==> file dialogs: the current folder instead of Recent, folders first, shortcuts in the side pane"
for s in org.gtk.Settings.FileChooser org.gtk.gtk4.Settings.FileChooser; do
  gsettings set $s startup-mode cwd; gsettings set $s sort-directories-first true; done
# the dialogs and Thunar read the same list; one the user already keeps is left alone
B="$HOME/.config/gtk-3.0/bookmarks"
[ -s "$B" ] || for d in DOWNLOAD DOCUMENTS PICTURES VIDEOS; do
  p=$(xdg-user-dir $d 2>/dev/null); p=${p%/}; [ -d "$p" ] && [ "$p" != "$HOME" ] && \
    python3 -c 'import pathlib, sys; print(pathlib.Path(sys.argv[1]).as_uri())' "$p"; done > "$B"
# Chrome's dialog is drawn by this service, which reads gtk.css only when it starts
systemctl --user try-restart xdg-desktop-portal-gtk.service 2>/dev/null

echo "==> xfconf"
while IFS='|' read -r ch p v; do
  [ -z "$ch" ] && continue
  xfconf-query -c "$ch" -p "$p" -s "$v" 2>/dev/null && continue
  case "$v" in true|false) t=bool;; ''|*[!0-9]*) t=string;; *) t=int;; esac
  xfconf-query -c "$ch" -p "$p" -n -t "$t" -s "$v"
done < "$F/xfconf/settings.txt"
# Thunar's list: Name 380, Size 80, Type 130, Date 110 px; sized to their content the columns outgrew the window
W=50,50,110,50,50,87,50,50,380,50,50,80,50,130; P=/last-details-view-column-widths
xfconf-query -c thunar -p $P -s $W 2>/dev/null || xfconf-query -c thunar -p $P -n -t string -s $W
for k in $(xfconf-query -c xfce4-desktop -l | grep last-image); do
  xfconf-query -c xfce4-desktop -p "$k" -s "$HOME/Pictures/Wallpapers/snowy-forest-night.jpg"; done

echo "==> workspaces, gestures, clipboard history, package cache"
xfconf-query -c xfwm4 -p /general/workspace_count -s 3
xfconf-query -c xfwm4 -p /general/workspace_names -n -t string -t string -t string -s Work -s Study -s Personal 2>/dev/null || \
  xfconf-query -c xfwm4 -p /general/workspace_names -t string -t string -t string -s Work -s Study -s Personal
[ -n "$LAPTOP" ] && sudo systemctl enable --now touchegg.service
systemctl --user daemon-reload && systemctl --user enable --now clipmenud.service
# pacman keeps every version it ever downloaded; paccache trims that weekly to the last three
sudo systemctl enable --now paccache.timer

echo "==> login screen + lock background"
sudo install -D -m 644 "$F/system/login-bg.png" /usr/share/backgrounds/radek/login-bg.png
sudo cp "$F/system/lightdm-gtk-greeter.conf" /etc/lightdm/lightdm-gtk-greeter.conf
"$HOME/.local/bin/lock-bg-make" >/dev/null
if [ -z "$LAPTOP" ] && [ -e /proc/driver/nvidia/version ]; then
  echo "==> NVIDIA: composition pipeline, picom repaints the whole screen"
  # with this driver picom's partial repaints show a window's previous frame every other frame
  sed -i 's/^use-damage = true;/use-damage = false;/' "$HOME/.config/picom/picom.conf"
  sudo install -D -m 644 "$F/system/30-nvidia.conf" /etc/X11/xorg.conf.d/30-nvidia.conf
  sudo rm -f /etc/X11/xorg.conf.d/30-nvidia-hotplug.conf
  # the X config applies from the next login, the metamode switches it on right away
  M=$(nvidia-settings -q CurrentMetaMode -t 2>/dev/null | sed 's/^.*:: //')
  case "$M" in *ForceCompositionPipeline=On*|'') ;; *)
    nvidia-settings --assign CurrentMetaMode="${M//\}/, ForceCompositionPipeline=On\}}" >/dev/null 2>&1;; esac
fi
xfconf-query -c xfce4-keyboard-shortcuts -p '/xfwm4/custom/<Super>Tab' -r 2>/dev/null
command -v skippy-xd >/dev/null || echo "!! install skippy-xd-git from AUR for the Super+Tab overview"

if [ "${1:-}" = "--boot" ] || [ "${2:-}" = "--boot" ]; then
  echo "==> GRUB theme + Plymouth splash (keeps a fallback initramfs without it)"
  sudo cp /boot/initramfs-linux.img /boot/initramfs-linux-fallback.img
  sudo mkdir -p /boot/grub/themes && sudo tar -C /boot/grub/themes -xzf "$F/system/grub-theme.tar.gz"
  grep -q 'plymouth' /etc/mkinitcpio.conf || sudo sed -i 's/^HOOKS=(base systemd /HOOKS=(base systemd plymouth /' /etc/mkinitcpio.conf
  grep -q 'splash' /etc/default/grub || sudo sed -i 's/^GRUB_CMDLINE_LINUX_DEFAULT="\(.*\) quiet /GRUB_CMDLINE_LINUX_DEFAULT="\1 quiet splash /' /etc/default/grub
  sudo sed -i '/^GRUB_THEME=/d' /etc/default/grub
  echo 'GRUB_THEME="/boot/grub/themes/tokyo-night-radek/theme.txt"' | sudo tee -a /etc/default/grub >/dev/null
  sudo plymouth-set-default-theme bgrt && sudo mkinitcpio -P && sudo grub-mkconfig -o /boot/grub/grub.cfg
fi

if [ "${1:-}" = "--panel" ]; then
  echo "==> panel layout"
  # xfconfd keeps the channel in memory and would write the old layout back
  xfce4-panel -q; pkill -x xfconfd; sleep 1
  cp "$F/xfconf/xfce4-panel.xml" "$HOME/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml"
  python3 "$F/share/panel_monitors.py" "$HOME/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml" \
    "$HOME/.config/xfce4/panel"
  setsid xfce4-panel >/dev/null 2>&1 &
else
  xfce4-panel -r
fi

echo "==> compositor"
pkill -x picom; sleep 1; setsid picom --config "$HOME/.config/picom/picom.conf" >/dev/null 2>&1 < /dev/null &

echo "==> panel popups, tray agents, screenshot daemon"
pkill -f '^python3 [^ ]*desktop-look/(calendar_popup|quick_settings).py'; sleep 0.5
setsid "$HOME/.local/bin/calendar-popup" --daemon >/dev/null 2>&1 < /dev/null &
setsid "$HOME/.local/bin/quick-settings" --daemon >/dev/null 2>&1 < /dev/null &
# nm-applet stays as the Wi-Fi password agent, as a hidden status notifier
pkill -x nm-applet; setsid nm-applet --indicator >/dev/null 2>&1 < /dev/null &
pkill -f '^/usr/bin/python /usr/bin/blueman-applet'; setsid blueman-applet >/dev/null 2>&1 < /dev/null &
command -v skippy-xd >/dev/null && ! pgrep -x skippy-xd >/dev/null && \
  setsid "$HOME/.local/bin/skippy" --start-daemon >/dev/null 2>&1 < /dev/null &
if pgrep -x flameshot >/dev/null; then pkill -x flameshot; sleep 1; setsid flameshot >/dev/null 2>&1 < /dev/null & fi

if [ -x "$HOME/Applications/Dicto.AppImage" ]; then
  # Dicto, the fork of Handy, owns the dictation keys; a running Handy would answer them too
  rm -f "$HOME/.config/autostart/handy-apprun.desktop" "$HOME/.config/autostart/Handy.desktop"
elif [ -x "$HOME/Applications/Handy.AppImage" ]; then
  "$HOME/.local/bin/handy-mono-tray"
  d="$HOME/.local/share/applications/handy.desktop"
  [ -f "$d" ] && sed -i "s|^Exec=.*|Exec=$HOME/Applications/Handy-app/AppRun|" "$d"
  # Handy's own autostart rewrites Exec to usr/bin/handy, which crashes outside AppRun
  S="$HOME/.local/share/com.pais.handy/settings_store.json"
  [ -f "$S" ] && sed -i 's/"autostart_enabled": *true/"autostart_enabled": false/' "$S"
  rm -f "$HOME/.config/autostart/Handy.desktop"
  printf '[Desktop Entry]\nType=Application\nName=Handy\nExec=%s\nStartupNotify=false\nTerminal=false\n' \
    "$HOME/Applications/Handy-app/AppRun" > "$HOME/.config/autostart/handy-apprun.desktop"
fi
echo "done. Log out and back in once so every app picks up fonts, cursor and the thunar style."
echo "backup: $BK"
