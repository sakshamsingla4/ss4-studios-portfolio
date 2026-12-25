#!/usr/bin/env python3
import sys
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk
from welcome_app import SS4WelcomeWizard

def main():
    wizard = SS4WelcomeWizard()
    wizard.connect("destroy", Gtk.main_quit)
    wizard.show_all()
    Gtk.main()

if __name__ == "__main__":
    main()
