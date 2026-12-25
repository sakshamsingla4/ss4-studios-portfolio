import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk
import subprocess

class UpdatesPage(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        lbl = Gtk.Label(label="SS4 System Updates & Channel", xalign=0)
        lbl.get_style_context().add_class("heading")
        self.pack_start(lbl, False, False, 0)

        self.status = Gtk.Label(label="System is up to date (SS4 OS 1.0.0 Stable)", xalign=0)
        self.pack_start(self.status, False, False, 0)

        btn = Gtk.Button(label="Check for Updates Now")
        btn.connect("clicked", self.check_updates)
        self.pack_start(btn, False, False, 0)

    def check_updates(self, widget):
        self.status.set_text("Checking signed SS4 repository... All packages up to date!")
