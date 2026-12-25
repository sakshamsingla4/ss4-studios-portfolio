import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk

from pages.network import NetworkPage
from pages.display import DisplayPage
from pages.sound import SoundPage
from pages.users import UsersPage
from pages.language import LanguagePage
from pages.themes import ThemesPage
from pages.updates import UpdatesPage
from pages.about import AboutPage
from pages.privacy import PrivacyPage

class SS4SettingsWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="SS4 System Settings")
        self.set_default_size(880, 560)
        self.set_position(Gtk.WindowPosition.CENTER)

        # Apply dark styling provider
        css_provider = Gtk.CssProvider()
        css_provider.load_from_data(b"""
            .sidebar { background-color: #0d1222; border-right: 1px solid #1e293b; }
            .sidebar list { background: transparent; }
            .sidebar row { padding: 12px; color: #94a3b8; font-weight: bold; border-left: 3px solid transparent; }
            .sidebar row:selected { background-color: #16203a; color: #00d4ff; border-left: 3px solid #00d4ff; }
            .page-container { background-color: #0a0e1a; padding: 24px; }
            .heading { font-size: 20px; font-weight: bold; color: #00d4ff; margin-bottom: 16px; }
        """)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        h_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        self.add(h_box)

        # Sidebar navigation
        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        sidebar.get_style_context().add_class("sidebar")
        sidebar.set_size_request(200, -1)
        h_box.pack_start(sidebar, False, False, 0)

        title_lbl = Gtk.Label(label="SS4 CONTROL")
        title_lbl.set_padding(16, 16)
        sidebar.pack_start(title_lbl, False, False, 0)

        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.BROWSE)
        self.listbox.connect("row-selected", self.on_category_selected)
        sidebar.pack_start(self.listbox, True, True, 0)

        # Stack for pages
        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stack.get_style_context().add_class("page-container")
        h_box.pack_start(self.stack, True, True, 0)

        # Pages mapping
        self.categories = [
            ("Network & Wi-Fi", NetworkPage()),
            ("Display & Screen", DisplayPage()),
            ("Sound & Audio", SoundPage()),
            ("Themes & Realms", ThemesPage()),
            ("Users & Accounts", UsersPage()),
            ("Language & Input", LanguagePage()),
            ("Updates & System", UpdatesPage()),
            ("Privacy & Security", PrivacyPage()),
            ("About SS4 OS", AboutPage()),
        ]

        for name, page_widget in self.categories:
            row = Gtk.ListBoxRow()
            lbl = Gtk.Label(label=name, xalign=0)
            row.add(lbl)
            self.listbox.add(row)
            self.stack.add_named(page_widget, name)

        self.listbox.select_row(self.listbox.get_row_at_index(0))

    def on_category_selected(self, listbox, row):
        if row is not None:
            idx = row.get_index()
            name = self.categories[idx][0]
            self.stack.set_visible_child_name(name)
