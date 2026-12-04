# What plays where: follows `pactl subscribe` for the status button and the on-screen display, moves
# the sound to a Bluetooth speaker or headphones when they connect, and back when they leave.
import os
import re
import subprocess
import time

from popup import sh
from gi.repository import GLib

# sink properties that turn a virtual sink into a mixer row: the app's binary, and what part of it
APP_SINK, APP_SINK_PART = 'desktop-look.app', 'desktop-look.app-part'
HEADPHONES = re.compile(r'head(phone|set)|ear(bud|phone)|airpods|\bbuds\b')
# a Bluetooth device that changes its profile drops its output and brings it back within seconds
BT_GRACE = 10
BT_OFF = os.path.expanduser('~/.config/desktop-look/no-bluetooth-follow')
# pactl ignores SIGPIPE and would outlive this daemon; the shell around it waits on a pipe that only
# closes when the daemon is gone, however it went, and then ends pactl
LISTEN = 'exec 3>&1 >/dev/null; pactl subscribe >&3 3>&- & exec 3>&-; read _; kill $! 2>/dev/null'


def pactl_blocks(out, head):
    """Splits `pactl list` output into (index, fields, properties) per object."""
    blocks = []
    for chunk in re.split(rf'^{head} #', out, flags=re.M)[1:]:
        index, _, body = chunk.partition('\n')
        blocks.append((int(index), dict(re.findall(r'^\t(\w[\w ]*): (.*)$', body, re.M)),
                       dict(re.findall(r'^\t\t([\w.-]+) = "(.*)"$', body, re.M))))
    return blocks


def kind(sink, sinks, sources, inputs, depth=0):
    """'headphones', 'display' or 'speaker': what the sink ends in."""
    index, fields, props = sink
    name = fields.get('Name', '')
    if props.get('node.virtual') == 'true' and depth < 3:
        # an equalizer or a loopback: the device it plays into counts
        group = props.get('node.link-group')
        target = next((f.get('Sink') for _, f, p in inputs
                       if group and p.get('node.link-group') == group), None)
        real = next((s for s in sinks if str(s[0]) == target and s[0] != index), None)
        return kind(real, sinks, sources, inputs, depth + 1) if real else 'speaker'
    text = ' '.join((name, fields.get('Description', ''), fields.get('Active Port', ''))).lower()
    if HEADPHONES.search(text):
        return 'headphones'
    if 'hdmi' in text or 'displayport' in text:
        return 'display'
    if props.get('device.bus') == 'usb' and name.startswith('alsa_output.'):
        # a USB card that also records is a headset; USB speakers and DACs have no microphone
        card = name[len('alsa_output.'):].rsplit('.', 1)[0]
        if any(s.startswith(f'alsa_input.{card}.') for s in sources):
            return 'headphones'
    return 'speaker'


class Sound:
    """The default output: its name, level and kind. Calls on_change() after every update and
    on_output() when the sound has moved to another output."""

    def __init__(self, on_change, on_output):
        self.on_change, self.on_output = on_change, on_output
        self.name = self.description = ''
        self.volume, self.muted, self.kind = 50, False, 'speaker'
        self.bluetooth = None  # address: output of each Bluetooth device; None until the first read
        self.left = {}  # address: when its output went away
        self.before = {}  # address: the output that played before the device took over
        self.outputs = []  # (name, kind) of every output a person can pick
        self.timers = {}
        self.listen()
        self.read_outputs()
        # a missed event must not leave a stale icon for long
        GLib.timeout_add_seconds(20, lambda: self.read_level() or True)

    def listen(self):
        try:
            self.proc = subprocess.Popen(['sh', '-c', LISTEN], stdin=subprocess.PIPE,
                                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                         env={**os.environ, 'LC_ALL': 'C.UTF-8'})
        except OSError:
            return self.retry()
        self.tail = b''
        GLib.io_add_watch(self.proc.stdout.fileno(), GLib.PRIORITY_DEFAULT,
                          GLib.IO_IN | GLib.IO_HUP, self.readable)

    def readable(self, fd, _condition):
        data = os.read(fd, 65536)
        if not data:
            # pipewire-pulse went away, as in a restart
            self.proc.stdout.close()
            self.proc.stdin.close()
            self.proc.wait()
            self.retry()
            return False
        *lines, self.tail = (self.tail + data).split(b'\n')
        for line in lines:
            self.event(line.decode('utf-8', 'replace'))
        return True

    def retry(self):
        def again():
            self.listen()
            self.read_outputs()
            return False
        GLib.timeout_add_seconds(3, again)

    def event(self, text):
        m = re.match(r"Event '(\w+)' on ([\w-]+) #", text)
        if not m:
            return
        what, where = m.groups()
        if (what, where) == ('change', 'sink'):
            self.later('level', 40, self.read_level)
        if where in ('sink', 'server', 'card') and (what, where) != ('change', 'sink'):
            # an output came or went, the default moved, or a card changed its port or profile
            self.later('outputs', 150, self.read_outputs)

    def later(self, key, ms, fn):
        def fire():
            del self.timers[key]
            fn()
            return False
        if key not in self.timers:
            self.timers[key] = GLib.timeout_add(ms, fire)

    def read_level(self, done=None):
        sh(['sh', '-c', 'pactl get-sink-volume @DEFAULT_SINK@; pactl get-sink-mute @DEFAULT_SINK@'],
           lambda out: self.got_level(out, done))

    def got_level(self, out, done):
        m = re.search(r'(\d+)%', out)
        if m:  # no answer while pipewire restarts: the last level stays
            self.volume, self.muted = int(m.group(1)), 'Mute: yes' in out
            self.on_change()
        if done:
            done()

    def read_outputs(self):
        sh(['sh', '-c', 'pactl get-default-sink; pactl list short sources; echo ///; '
            'pactl list sinks; echo ///; pactl list sink-inputs'], self.got_outputs)

    def got_outputs(self, out):
        default, _, rest = out.partition('\n')
        parts = rest.split('///\n')
        default = default.strip()
        if len(parts) != 3 or not default:
            return  # pipewire is restarting
        sources = [line.split('\t')[1] for line in parts[0].splitlines() if line.count('\t')]
        sinks, inputs = pactl_blocks(parts[1], 'Sink'), pactl_blocks(parts[2], 'Sink Input')
        current = next((s for s in sinks if s[1].get('Name') == default), None)
        previous, moved = self.name, bool(self.name) and default != self.name
        self.outputs = [(s[1].get('Name', ''), kind(s, sinks, sources, inputs))
                        for s in sinks if APP_SINK not in s[2]]
        if current:
            fields = current[1]
            self.name, self.description = default, fields.get('Description', default)
            self.kind = dict(self.outputs).get(default, 'speaker')
            level = re.search(r'(\d+)%', fields.get('Volume', ''))
            self.volume = int(level.group(1)) if level else self.volume
            self.muted = fields.get('Mute') == 'yes'
        self.follow_bluetooth(sinks, previous)
        self.on_change()
        if moved and current:
            self.on_output()

    def follow_bluetooth(self, sinks, previous):
        now = time.monotonic()
        here = {}
        for _, fields, props in sinks:
            name = fields.get('Name', '')
            if name.startswith('bluez_output.') and APP_SINK not in props:
                here[name.split('.')[1]] = name
        if self.bluetooth is not None:
            for address in self.bluetooth.keys() - here.keys():
                self.left[address] = now
                if self.bluetooth[address] == previous:
                    GLib.timeout_add_seconds(BT_GRACE, self.give_back, address, previous)
            for address in here.keys() - self.bluetooth.keys():
                fresh = now - self.left.get(address, -BT_GRACE) >= BT_GRACE
                if fresh and here[address] != self.name and not os.path.exists(BT_OFF):
                    self.before[address] = self.name
                    sh(['pactl', 'set-default-sink', here[address]])
        self.bluetooth = here

    def give_back(self, address, gone):
        """The device that was playing is gone for good: back to the output from before it."""
        target = self.before.pop(address, None)
        if address in self.bluetooth or target not in dict(self.outputs):
            return False

        def chosen(out):
            # WirePlumber still wants the vanished output, so nobody has picked another one since
            if f'"name":"{gone}"' in out.replace(' ', ''):
                sh(['pactl', 'set-default-sink', target])
        sh(['pw-metadata', '-n', 'default', '0', 'default.configured.audio.sink'], chosen)
        return False

    def mic_muted(self, done):
        sh(['pactl', 'get-source-mute', '@DEFAULT_SOURCE@'], lambda out: done('yes' in out))
