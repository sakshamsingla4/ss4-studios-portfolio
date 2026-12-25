#!/usr/bin/env python3
"""
SS4 Studios OS Launcher
Automatically starts an HTTP server and launches the default browser.
"""
import http.server
import socketserver
import webbrowser
import os
import sys

PORT = 8080

class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        # Enable caching-free live dev headers
        self.send_header('Cache-Control', 'no-store, must-revalidate')
        super().end_headers()

def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    url = f"http://localhost:{PORT}/"
    print("=" * 60)
    print("  SS4 STUDIOS CUSTOM OPERATING SYSTEM (SCI-FI ZERO-G EDITION)")
    print(f"  Live Server running at: {url}")
    print("  Press Ctrl+C to terminate the OS session.")
    print("=" * 60)
    
    webbrowser.open(url)
    
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down SS4 Studios OS...")
            sys.exit(0)

if __name__ == '__main__':
    main()
