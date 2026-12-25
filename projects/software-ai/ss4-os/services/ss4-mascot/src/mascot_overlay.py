import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GLib
import psutil
import random

class SS4MascotOverlay(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_title("SS4 Desktop Mascot")
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_app_paintable(True)
        
        # Transparent background support
        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None and screen.is_composited():
            self.set_visual(visual)

        self.set_default_size(240, 260)
        
        # Position at bottom right
        screen_geom = screen.get_display().get_primary_monitor().get_geometry()
        self.move(screen_geom.width - 270, screen_geom.height - 320)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.add(vbox)

        # Mascot Speech Bubble
        self.bubble = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.bubble.get_style_context().add_class("bubble")
        self.bubble_lbl = Gtk.Label(label="Greetings, Traveler! All systems in Nexus Realm operating at peak stability.")
        self.bubble_lbl.set_line_wrap(True)
        self.bubble_lbl.set_max_width_chars(24)
        self.bubble.pack_start(self.bubble_lbl, True, True, 8)
        vbox.pack_start(self.bubble, False, False, 0)

        # Mascot Visual (Placeholder SVG / Drawing Area)
        self.avatar = Gtk.DrawingArea()
        self.avatar.set_size_request(160, 160)
        self.avatar.connect("draw", self.draw_mascot)
        vbox.pack_start(self.avatar, True, True, 0)

        # Tips list for idle animation
        self.tips = [
            "Need to focus? Launch the Focus Mode training timer!",
            "Did you know? You can switch Realms anytime from SS4 Settings.",
            "System stats look strong! CPU and Mana levels are balanced.",
            "Sakura Realm is perfect for relaxed comic reading.",
            "Original character design © SS4 Studios. Ready for quests!"
        ]

        # Timer for periodic comments
        GLib.timeout_add_seconds(30, self.on_timer)

    def draw_mascot(self, widget, cr):
        # Draw sleek anime chibi mascot placeholder with cyan halo
        cr.set_source_rgba(0.0, 0.83, 1.0, 0.8) # #00d4ff
        cr.arc(80, 80, 60, 0, 6.28)
        cr.set_line_width(3)
        cr.stroke_preserve()
        cr.set_source_rgba(0.04, 0.06, 0.12, 0.9)
        cr.fill()

        # Face features
        cr.set_source_rgb(0.0, 0.83, 1.0)
        cr.arc(60, 70, 6, 0, 6.28)
        cr.arc(100, 70, 6, 0, 6.28)
        cr.fill()

        # Smile
        cr.arc(80, 85, 16, 0.2, 2.94)
        cr.set_line_width(2)
        cr.stroke()

    def on_timer(self):
        tip = random.choice(self.tips)
        self.bubble_lbl.set_text(tip)
        return True
