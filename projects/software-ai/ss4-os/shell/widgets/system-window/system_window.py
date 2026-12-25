#!/usr/bin/env python3
# ==============================================================================
# SS4 RPG System Window
# Translates operating system telemetry into a gamified Hunter/Player Status Window
# CPU Load      -> Strength (STR)
# RAM Use       -> Mana (MP)
# Battery Level -> Aura / Stamina (STA)
# Disk Space    -> Inventory Capacity (INV)
# Network Speed -> Agility (AGI)
# App Focus Time-> Daily Player XP & Hunter Rank (F to S)
# ==============================================================================
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GLib
import psutil
import time

class SS4SystemWindow(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_title("STATUS WINDOW")
        self.set_default_size(360, 480)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_decorated(False)
        self.set_keep_above(True)

        self.plain_mode = False  # Toggle between RPG attributes and raw percentages

        # Styling
        css = Gtk.CssProvider()
        css.load_from_data(b"""
            window {
                background: rgba(10, 14, 26, 0.92);
                border: 2px solid #00d4ff;
                border-radius: 12px;
                box-shadow: 0 0 20px rgba(0, 212, 255, 0.45);
            }
            .header {
                font-family: 'Noto Sans', sans-serif;
                font-weight: 900;
                font-size: 20px;
                color: #00d4ff;
                letter-spacing: 4px;
                text-shadow: 0 0 8px #00d4ff;
            }
            .rank-badge {
                background: #7c3aed;
                color: #ffffff;
                font-weight: bold;
                padding: 4px 10px;
                border-radius: 6px;
                font-size: 14px;
            }
            .stat-label {
                font-size: 13px;
                font-weight: bold;
                color: #94a3b8;
            }
            .stat-value {
                font-size: 15px;
                font-weight: bold;
                color: #ffffff;
            }
        """)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        vbox.set_margin_top(20)
        vbox.set_margin_bottom(20)
        vbox.set_margin_start(20)
        vbox.set_margin_end(20)
        self.add(vbox)

        # Header Title & Hunter Rank
        h_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        vbox.pack_start(h_box, False, False, 0)

        t_lbl = Gtk.Label(label="[ STATUS WINDOW ]", xalign=0)
        t_lbl.get_style_context().add_class("header")
        h_box.pack_start(t_lbl, True, True, 0)

        self.rank_lbl = Gtk.Label(label="RANK: S")
        self.rank_lbl.get_style_context().add_class("rank-badge")
        h_box.pack_end(self.rank_lbl, False, False, 0)

        # Separator line
        vbox.pack_start(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL), False, False, 0)

        # Attribute Bars Grid
        self.grid = Gtk.Grid()
        self.grid.set_column_spacing(12)
        self.grid.set_row_spacing(12)
        vbox.pack_start(self.grid, True, True, 0)

        # Create stat rows
        self.stats = {}
        row_defs = [
            ("str", "Strength (CPU)", "0%"),
            ("mana", "Mana (RAM)", "0%"),
            ("aura", "Aura (Battery)", "100%"),
            ("inv", "Inventory (Disk)", "0%"),
            ("agi", "Agility (Network)", "Active"),
            ("xp", "Daily Player XP", "Level 1 (450 XP)")
        ]

        for i, (key, title, init_val) in enumerate(row_defs):
            lbl_title = Gtk.Label(label=title, xalign=0)
            lbl_title.get_style_context().add_class("stat-label")
            
            lbl_val = Gtk.Label(label=init_val, xalign=1)
            lbl_val.get_style_context().add_class("stat-value")
            
            prog = Gtk.ProgressBar()
            prog.set_size_request(200, 8)
            
            self.grid.attach(lbl_title, 0, i*2, 1, 1)
            self.grid.attach(lbl_val, 1, i*2, 1, 1)
            self.grid.attach(prog, 0, i*2+1, 2, 1)
            
            self.stats[key] = (lbl_title, lbl_val, prog)

        # Bottom buttons (Plain Mode toggle & Close)
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        vbox.pack_end(btn_box, False, False, 0)

        self.btn_mode = Gtk.Button(label="Toggle Plain Mode")
        self.btn_mode.connect("clicked", self.toggle_plain_mode)
        btn_box.pack_start(self.btn_mode, True, True, 0)

        btn_close = Gtk.Button(label="Dismiss")
        btn_close.connect("clicked", lambda b: self.destroy())
        btn_box.pack_end(btn_close, False, False, 0)

        # Refresh timer (every 1 second)
        GLib.timeout_add_seconds(1, self.update_telemetry)
        self.update_telemetry()

    def update_telemetry(self):
        # 1. CPU -> Strength
        cpu = psutil.cpu_percent()
        # 2. RAM -> Mana
        ram = psutil.virtual_memory().percent
        # 3. Disk -> Inventory
        disk = psutil.disk_usage('/').percent
        # 4. Battery -> Aura
        bat = psutil.sensors_battery()
        bat_pct = bat.percent if bat else 100

        if not self.plain_mode:
            self.stats["str"][1].set_text(f"{int(cpu * 10)} STR")
            self.stats["mana"][1].set_text(f"{int(ram * 12)} / 1200 MP")
            self.stats["aura"][1].set_text(f"{int(bat_pct)} STA")
            self.stats["inv"][1].set_text(f"{disk}% Used")
        else:
            self.stats["str"][1].set_text(f"CPU: {cpu}%")
            self.stats["mana"][1].set_text(f"RAM: {ram}%")
            self.stats["aura"][1].set_text(f"BAT: {bat_pct}%")
            self.stats["inv"][1].set_text(f"DISK: {disk}%")

        self.stats["str"][2].set_fraction(cpu / 100.0)
        self.stats["mana"][2].set_fraction(ram / 100.0)
        self.stats["aura"][2].set_fraction(bat_pct / 100.0)
        self.stats["inv"][2].set_fraction(disk / 100.0)
        self.stats["xp"][2].set_fraction(0.65)
        return True

    def toggle_plain_mode(self, btn):
        self.plain_mode = not self.plain_mode
        if self.plain_mode:
            self.stats["str"][0].set_text("Processor Usage")
            self.stats["mana"][0].set_text("Memory Consumption")
            self.stats["aura"][0].set_text("Battery Reserve")
            self.stats["inv"][0].set_text("Primary Storage")
        else:
            self.stats["str"][0].set_text("Strength (CPU)")
            self.stats["mana"][0].set_text("Mana (RAM)")
            self.stats["aura"][0].set_text("Aura (Battery)")
            self.stats["inv"][0].set_text("Inventory (Disk)")

def main():
    win = SS4SystemWindow()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()

if __name__ == "__main__":
    main()
