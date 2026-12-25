import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk
import subprocess

class NetworkPage(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        lbl = Gtk.Label(label="Network & Wi-Fi Management", xalign=0)
        lbl.get_style_context().add_class("heading")
        self.pack_start(lbl, False, False, 0)

        switch_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        sw_lbl = Gtk.Label(label="Wi-Fi Radio", xalign=0)
        self.wifi_switch = Gtk.Switch()
        self.wifi_switch.set_active(True)
        self.wifi_switch.connect("notify::active", self.on_wifi_toggled)
        switch_box.pack_start(sw_lbl, True, True, 0)
        switch_box.pack_start(self.wifi_switch, False, False, 0)
        self.pack_start(switch_box, False, False, 0)

        self.status_lbl = Gtk.Label(label="Network state: Active (Connected)", xalign=0)
        self.pack_start(self.status_lbl, False, False, 0)

    def on_wifi_toggled(self, switch, gparam):
        state = "on" if switch.get_active() else "off"
        try:
            subprocess.run(["nmcli", "radio", "wifi", state], check=False)
            self.status_lbl.set_text(f"Wi-Fi switched: {state.upper()}")
        except Exception as e:
            self.status_lbl.set_text(f"Error: {e}")
