import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk
import subprocess
import os

class SS4MediaApp(Gtk.Window):
    def __init__(self):
        super().__init__(title="SS4 Media Hub")
        self.set_default_size(880, 520)
        self.set_position(Gtk.WindowPosition.CENTER)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        vbox.set_margin_top(16)
        vbox.set_margin_bottom(16)
        vbox.set_margin_start(16)
        vbox.set_margin_end(16)
        self.add(vbox)

        # Header Title
        title = Gtk.Label(label="SS4 Anime & Media Hub", xalign=0)
        title.get_style_context().add_class("title")
        vbox.pack_start(title, False, False, 0)

        # Video canvas placeholder
        self.video_area = Gtk.DrawingArea()
        self.video_area.set_size_request(-1, 320)
        vbox.pack_start(self.video_area, True, True, 0)

        # Controls
        ctrls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        vbox.pack_start(ctrls, False, False, 0)

        self.btn_play = Gtk.Button(label="▶ Play")
        self.btn_play.connect("clicked", self.on_play)
        ctrls.pack_start(self.btn_play, False, False, 0)

        btn_open = Gtk.Button(label="Open Video / Track...")
        btn_open.connect("clicked", self.on_open)
        ctrls.pack_start(btn_open, False, False, 0)

        self.status = Gtk.Label(label="Engine: Subtitle-enabled GStreamer / VLC core")
        ctrls.pack_end(self.status, False, False, 0)

    def on_play(self, btn):
        if btn.get_label() == "▶ Play":
            btn.set_label("⏸ Pause")
        else:
            btn.set_label("▶ Play")

    def on_open(self, btn):
        dialog = Gtk.FileChooserDialog(
            title="Open Anime Video / Music", parent=self, action=Gtk.FileChooserAction.OPEN
        )
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        if dialog.run() == Gtk.ResponseType.OK:
            path = dialog.get_filename()
            self.status.set_text(f"Loaded: {os.path.basename(path)}")
        dialog.destroy()
