import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk
import subprocess

class SS4StoreApp(Gtk.Window):
    def __init__(self):
        super().__init__(title="SS4 Software Store")
        self.set_default_size(920, 600)
        self.set_position(Gtk.WindowPosition.CENTER)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        vbox.set_margin_top(20)
        vbox.set_margin_bottom(20)
        vbox.set_margin_start(24)
        vbox.set_margin_end(24)
        self.add(vbox)

        # Header Search Bar
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        vbox.pack_start(header, False, False, 0)

        self.search_entry = Gtk.SearchEntry()
        self.search_entry.set_placeholder_text("Search apps, utilities, manga tools...")
        header.pack_start(self.search_entry, True, True, 0)

        btn_search = Gtk.Button(label="Search")
        btn_search.connect("clicked", self.on_search)
        header.pack_start(btn_search, False, False, 0)

        # Featured Showcase
        featured = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        featured.get_style_context().add_class("featured-banner")
        f_title = Gtk.Label(label="Featured Anime & Creator Suite", xalign=0)
        f_title.get_style_context().add_class("title")
        featured.pack_start(f_title, False, False, 0)
        vbox.pack_start(featured, False, False, 0)

        # App List / Catalog
        self.scroll = Gtk.ScrolledWindow()
        vbox.pack_start(self.scroll, True, True, 0)

        self.grid = Gtk.Grid()
        self.grid.set_column_spacing(16)
        self.grid.set_row_spacing(16)
        self.scroll.add(self.grid)

        # Populate sample apps
        catalog = [
            ("SS4 Manga Reader", "Authentic right-to-left comic reader", "Installed"),
            ("SS4 Media Hub", "Subtitle-enabled anime video & audio player", "Installed"),
            ("GIMP", "GNU Image Manipulation and digital art tool", "Install"),
            ("Blender", "3D creation and anime modeling suite", "Install"),
            ("Obsidian / Notes", "Connected markdown knowledge base", "Install"),
            ("VS Code / Codium", "Code editor with full extensions support", "Install"),
        ]

        for idx, (app_name, desc, status) in enumerate(catalog):
            row = idx // 2
            col = idx % 2
            card = self.create_app_card(app_name, desc, status)
            self.grid.attach(card, col, row, 1, 1)

    def create_app_card(self, name, desc, status):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_size_request(380, 100)
        box.get_style_context().add_class("app-card")

        t = Gtk.Label(label=name, xalign=0)
        t.get_style_context().add_class("app-title")
        d = Gtk.Label(label=desc, xalign=0)
        d.set_line_wrap(True)

        btn = Gtk.Button(label=status)
        if status == "Installed":
            btn.set_sensitive(False)
        else:
            btn.get_style_context().add_class("suggested-action")
            btn.connect("clicked", lambda b, n=name: self.install_app(n, b))

        box.pack_start(t, False, False, 0)
        box.pack_start(d, True, True, 0)
        box.pack_end(btn, False, False, 0)
        return box

    def on_search(self, btn):
        q = self.search_entry.get_text()
        print(f"[*] Querying apt repository for '{q}'...")

    def install_app(self, app_name, btn):
        btn.set_label("Installing...")
        btn.set_sensitive(False)
        print(f"[*] Installing package: {app_name}")
