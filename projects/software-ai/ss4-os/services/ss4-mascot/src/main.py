#!/usr/bin/env python3
import sys
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GLib
from mascot_overlay import SS4MascotOverlay

def main():
    mascot = SS4MascotOverlay()
    mascot.show_all()
    Gtk.main()

if __name__ == "__main__":
    main()
