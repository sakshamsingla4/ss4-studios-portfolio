import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk

class AboutPage(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        lbl = Gtk.Label(label="About SS4 OS", xalign=0)
        lbl.get_style_context().add_class("heading")
        self.pack_start(lbl, False, False, 0)

        info = (
            "SS4 OS Version: 1.0.0 (Codename Nexus)\n"
            "Owner & Creator: Saksham Singla\n"
            "Studio: SS4 Studios\n"
            "Build Base: Debian 12 (Bookworm) with SS4 Proprietary Shell Layer\n"
            "Zero Cost, Zero Telemetry, Anime Identity."
        )
        self.pack_start(Gtk.Label(label=info, xalign=0), False, False, 0)
