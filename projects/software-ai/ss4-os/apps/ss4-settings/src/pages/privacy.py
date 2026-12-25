import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk

class PrivacyPage(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        lbl = Gtk.Label(label="Privacy & Security Matrix", xalign=0)
        lbl.get_style_context().add_class("heading")
        self.pack_start(lbl, False, False, 0)

        c1 = Gtk.CheckButton(label="No Telemetry: Commercial metrics collection is permanently DISABLED")
        c1.set_active(True)
        c1.set_sensitive(False)
        self.pack_start(c1, False, False, 0)

        c2 = Gtk.CheckButton(label="UFW Firewall: Active with default-deny incoming rules")
        c2.set_active(True)
        c2.set_sensitive(False)
        self.pack_start(c2, False, False, 0)

        self.crash_opt = Gtk.CheckButton(label="Opt-in to local diagnostic crash logs")
        self.pack_start(self.crash_opt, False, False, 0)
