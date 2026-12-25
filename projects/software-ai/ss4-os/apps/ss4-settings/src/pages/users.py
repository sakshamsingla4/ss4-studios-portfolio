import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk

class UsersPage(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        lbl = Gtk.Label(label="User Accounts", xalign=0)
        lbl.get_style_context().add_class("heading")
        self.pack_start(lbl, False, False, 0)
        info = Gtk.Label(label="Current Session: Standard User (sudo enabled)", xalign=0)
        self.pack_start(info, False, False, 0)
