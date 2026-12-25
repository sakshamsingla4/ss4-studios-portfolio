#!/usr/bin/env python3
import sys
import argparse
import subprocess

def check_updates():
    print("[*] SS4 Updater: Synchronizing package indexes from signed SS4 repository...")
    try:
        subprocess.run(["apt-get", "update"], check=True)
        res = subprocess.run(["apt-get", "--just-print", "upgrade"], capture_output=True, text=True)
        upgradable = [l for l in res.stdout.splitlines() if l.startswith("Inst ")]
        print(f"[✓] {len(upgradable)} updates available for SS4 OS.")
        return upgradable
    except Exception as e:
        print(f"[!] Update check failed: {e}")
        return []

def apply_updates():
    print("[*] SS4 Updater: Applying system updates safely...")
    try:
        subprocess.run(["apt-get", "dist-upgrade", "-y"], check=True)
        print("[✓] All updates successfully applied.")
    except Exception as e:
        print(f"[!] Upgrade failed: {e}")

if __name__ == "__main__":
    if "--apply" in sys.argv:
        apply_updates()
    else:
        check_updates()
