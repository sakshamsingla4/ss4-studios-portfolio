import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GdkPixbuf
import os
import zipfile

class SS4MangaApp(Gtk.Window):
    def __init__(self):
        super().__init__(title="SS4 Manga Reader")
        self.set_default_size(960, 640)
        self.set_position(Gtk.WindowPosition.CENTER)

        self.library_dir = os.path.expanduser("~/Manga")
        os.makedirs(self.library_dir, exist_ok=True)

        self.is_rtl = True  # Right-to-Left standard manga reading mode
        self.current_pages = []
        self.current_page_idx = 0

        # UI Layout
        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.add(vbox)

        # Toolbar
        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        toolbar.set_margin_top(8)
        toolbar.set_margin_bottom(8)
        toolbar.set_margin_start(12)
        toolbar.set_margin_end(12)
        vbox.pack_start(toolbar, False, False, 0)

        btn_open = Gtk.Button(label="Open Comic (.cbz / .pdf)")
        btn_open.connect("clicked", self.on_open_file)
        toolbar.pack_start(btn_open, False, False, 0)

        self.btn_rtl = Gtk.ToggleButton(label="Mode: Right-to-Left (Manga)")
        self.btn_rtl.set_active(True)
        self.btn_rtl.connect("toggled", self.on_toggle_rtl)
        toolbar.pack_start(self.btn_rtl, False, False, 0)

        self.page_lbl = Gtk.Label(label="Page: 0 / 0")
        toolbar.pack_end(self.page_lbl, False, False, 0)

        # Image Viewer Area
        self.scroll = Gtk.ScrolledWindow()
        self.image_widget = Gtk.Image()
        self.scroll.add(self.image_widget)
        vbox.pack_start(self.scroll, True, True, 0)

        # Navigation Bar
        nav = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        nav.set_margin_bottom(12)
        vbox.pack_start(nav, False, False, 0)

        self.btn_prev = Gtk.Button(label="< Previous")
        self.btn_prev.connect("clicked", self.prev_page)
        self.btn_next = Gtk.Button(label="Next >")
        self.btn_next.connect("clicked", self.next_page)

        nav.set_center_widget(Gtk.Box(spacing=8))
        nav.get_center_widget().pack_start(self.btn_prev, False, False, 0)
        nav.get_center_widget().pack_start(self.btn_next, False, False, 0)

    def on_toggle_rtl(self, btn):
        self.is_rtl = btn.get_active()
        btn.set_label("Mode: Right-to-Left (Manga)" if self.is_rtl else "Mode: Left-to-Right (Western)")

    def on_open_file(self, btn):
        dialog = Gtk.FileChooserDialog(
            title="Choose Manga / Comic Book",
            parent=self,
            action=Gtk.FileChooserAction.OPEN
        )
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        
        res = dialog.run()
        if res == Gtk.ResponseType.OK:
            path = dialog.get_filename()
            self.load_archive(path)
        dialog.destroy()

    def load_archive(self, path):
        if zipfile.is_zipfile(path):
            with zipfile.ZipFile(path, 'r') as z:
                imgs = [f for f in z.namelist() if f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp'))]
                self.current_pages = sorted(imgs)
                self.current_page_idx = 0
                self.page_lbl.set_text(f"Page: 1 / {len(self.current_pages)}")
                print(f"[✓] Loaded {len(imgs)} pages from {path}")

    def next_page(self, btn):
        if self.current_pages and self.current_page_idx < len(self.current_pages) - 1:
            self.current_page_idx += 1
            self.page_lbl.set_text(f"Page: {self.current_page_idx + 1} / {len(self.current_pages)}")

    def prev_page(self, btn):
        if self.current_pages and self.current_page_idx > 0:
            self.current_page_idx -= 1
            self.page_lbl.set_text(f"Page: {self.current_page_idx + 1} / {len(self.current_pages)}")
