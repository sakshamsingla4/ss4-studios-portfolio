import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk
import os

class SS4WelcomeWizard(Gtk.Window):
    def __init__(self):
        super().__init__(title="Welcome to SS4 OS")
        self.set_default_size(720, 480)
        self.set_position(Gtk.WindowPosition.CENTER)

        # Style provider
        css_provider = Gtk.CssProvider()
        css_provider.load_from_data(b"""
            window { background-color: #0a0e1a; color: #ffffff; }
            .title { font-size: 24px; font-weight: bold; color: #00d4ff; }
            .subtitle { font-size: 14px; color: #94a3b8; }
            .card { background-color: #121829; border: 1px solid #1e293b; border-radius: 8px; padding: 20px; }
        """)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        vbox.set_margin_top(30)
        vbox.set_margin_bottom(30)
        vbox.set_margin_start(40)
        vbox.set_margin_end(40)
        self.add(vbox)

        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        vbox.pack_start(self.stack, True, True, 0)

        # Slide 1: Welcome
        s1 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        s1.get_style_context().add_class("card")
        t1 = Gtk.Label(label="Welcome to SS4 OS", xalign=0)
        t1.get_style_context().add_class("title")
        d1 = Gtk.Label(
            label="An everyday desktop operating system that feels like living inside an anime world.\n"
                  "Engineered with a stable Debian Linux foundation and a bespoke anime shell.",
            xalign=0
        )
        d1.get_style_context().add_class("subtitle")
        s1.pack_start(t1, False, False, 0)
        s1.pack_start(d1, False, False, 0)
        self.stack.add_named(s1, "page1")

        # Slide 2: Realm Selection
        s2 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        s2.get_style_context().add_class("card")
        t2 = Gtk.Label(label="Choose Your Starting Realm", xalign=0)
        t2.get_style_context().add_class("title")
        s2.pack_start(t2, False, False, 0)
        self.realm_combo = Gtk.ComboBoxText()
        self.realm_combo.append_text("Nexus (Futuristic Sci-Fi HUD)")
        self.realm_combo.append_text("Shadow Village (Dark Action Ninja)")
        self.realm_combo.append_text("Arcane (Fantasy System RPG)")
        self.realm_combo.append_text("Sakura (Cozy Pastel Anime)")
        self.realm_combo.set_active(0)
        s2.pack_start(self.realm_combo, False, False, 0)
        self.stack.add_named(s2, "page2")

        # Slide 3: All Set
        s3 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        s3.get_style_context().add_class("card")
        t3 = Gtk.Label(label="You're Ready to Explore!", xalign=0)
        t3.get_style_context().add_class("title")
        d3 = Gtk.Label(
            label="Launch apps from the Whisker Menu in the panel.\n"
                  "Try out SS4 Manga Reader, the SS4 Media Hub, or summon the Mascot Companion anytime.",
            xalign=0
        )
        s3.pack_start(t3, False, False, 0)
        s3.pack_start(d3, False, False, 0)
        self.stack.add_named(s3, "page3")

        # Controls
        ctrl = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        vbox.pack_start(ctrl, False, False, 0)

        self.btn_next = Gtk.Button(label="Next >")
        self.btn_next.get_style_context().add_class("suggested-action")
        self.btn_next.connect("clicked", self.on_next)
        ctrl.pack_end(self.btn_next, False, False, 0)

        self.current_page = 1

    def on_next(self, widget):
        if self.current_page == 1:
            self.stack.set_visible_child_name("page2")
            self.current_page = 2
        elif self.current_page == 2:
            self.stack.set_visible_child_name("page3")
            self.btn_next.set_label("Start SS4 OS")
            self.current_page = 3
        else:
            self.close()
