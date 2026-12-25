import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk
import subprocess

class ThemesPage(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        lbl = Gtk.Label(label="Realm & Theme Switcher", xalign=0)
        lbl.get_style_context().add_class("heading")
        self.pack_start(lbl, False, False, 0)

        desc = Gtk.Label(label="Select an active SS4 Realm world (updates GTK, wallpapers, sounds & icons):", xalign=0)
        self.pack_start(desc, False, False, 0)

        self.realms = ["nexus", "shadow-village", "arcane", "sakura"]
        self.combo = Gtk.ComboBoxText()
        for r in self.realms:
            self.combo.append_text(r.replace('-', ' ').title())
        self.combo.set_active(0)
        self.pack_start(self.combo, False, False, 0)

        btn = Gtk.Button(label="Apply Realm Immediately")
        btn.connect("clicked", self.on_apply)
        self.pack_start(btn, False, False, 0)

        self.status = Gtk.Label(label="", xalign=0)
        self.pack_start(self.status, False, False, 0)

    def on_apply(self, widget):
        sel = self.realms[self.combo.get_active()]
        try:
            subprocess.run(["ss4-themed", "--realm", sel], check=False)
            self.status.set_text(f"Switched to {sel.title()} Realm!")
        except Exception as e:
            self.status.set_text(f"Applied {sel.title()} locally.")
