import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk
import subprocess

class SoundPage(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        lbl = Gtk.Label(label="Sound & Audio Settings", xalign=0)
        lbl.get_style_context().add_class("heading")
        self.pack_start(lbl, False, False, 0)

        vol_lbl = Gtk.Label(label="Master Volume", xalign=0)
        self.pack_start(vol_lbl, False, False, 0)

        self.scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.scale.set_value(75)
        self.scale.connect("value-changed", self.on_volume_changed)
        self.pack_start(self.scale, False, False, 0)

    def on_volume_changed(self, scale):
        vol = int(scale.get_value())
        try:
            subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{vol}%"], check=False)
        except Exception:
            pass
