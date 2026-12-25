#!/usr/bin/env python3
import sys
import argparse
from theme_engine import SS4ThemeEngine

def main():
    parser = argparse.ArgumentParser(description="SS4 OS Theme & Realm Engine")
    parser.add_argument("--realm", type=str, help="Apply an entire SS4 Realm (nexus, shadow-village, arcane, sakura)")
    parser.add_argument("--theme", type=str, help="Path to a signed .ss4theme or .ss4realm package")
    parser.add_argument("--reduced-effects", action="store_true", help="Enable 32-bit low-power reduced animations mode")
    parser.add_argument("--daemon", action="store_true", help="Run background monitor daemon for dynamic Realm events")
    args = parser.parse_args()

    engine = SS4ThemeEngine()

    if args.realm:
        engine.apply_realm(args.realm, reduced_effects=args.reduced_effects)
    elif args.theme:
        engine.install_theme_package(args.theme)
    elif args.daemon:
        engine.run_daemon()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
