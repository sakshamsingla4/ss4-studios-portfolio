import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk

class LanguagePage(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        lbl = Gtk.Label(label="Language & Keyboard Input", xalign=0)
        lbl.get_style_context().add_class("heading")
        self.pack_start(lbl, False, False, 0)

        self.combo = Gtk.ComboBoxText()
        self.combo.append_text("English (United States)")
        self.combo.append_text("हिन्दी (Hindi - India)")
        self.combo.set_active(0)
        self.pack_start(self.combo, False, False, 0)
