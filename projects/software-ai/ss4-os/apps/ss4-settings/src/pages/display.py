import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk
import subprocess

class DisplayPage(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        lbl = Gtk.Label(label="Display & Screen Resolution", xalign=0)
        lbl.get_style_context().add_class("heading")
        self.pack_start(lbl, False, False, 0)

        res_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        res_lbl = Gtk.Label(label="Resolution:", xalign=0)
        self.combo = Gtk.ComboBoxText()
        self.combo.append_text("1920x1080 (16:9)")
        self.combo.append_text("1366x768 (16:9)")
        self.combo.append_text("1280x720 (16:9)")
        self.combo.append_text("1024x768 (4:3)")
        self.combo.set_active(0)
        res_box.pack_start(res_lbl, False, False, 0)
        res_box.pack_start(self.combo, True, True, 0)
        self.pack_start(res_box, False, False, 0)

        btn = Gtk.Button(label="Apply Display Configuration")
        btn.connect("clicked", self.apply_resolution)
        self.pack_start(btn, False, False, 0)

    def apply_resolution(self, widget):
        res = self.combo.get_active_text().split()[0]
        try:
            subprocess.run(["xrandr", "-s", res], check=False)
        except Exception:
            pass
