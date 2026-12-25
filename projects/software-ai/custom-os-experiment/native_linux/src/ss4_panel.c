/**
 * SS4 Studios Native Panel & HUD (C / X11)
 * Native Linux status bar and dock with real-time system metrics.
 */

#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/Xatom.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/utsname.h>

static Display* dpy;
static Window win;
static GC gc;
static int screen;
static int screen_w;
static unsigned long col_bg, col_accent, col_text, col_dim;

static void draw_hud(void) {
    XSetForeground(dpy, gc, col_bg);
    XFillRectangle(dpy, win, gc, 0, 0, screen_w, 36);

    // Cyan bottom border
    XSetForeground(dpy, gc, col_accent);
    XDrawLine(dpy, win, gc, 0, 35, screen_w, 35);

    // Brand
    XSetForeground(dpy, gc, col_accent);
    XDrawString(dpy, win, gc, 16, 22, "[*] SS4 STUDIOS OS // NATIVE LINUX KERNEL", 41);

    // System Uname
    struct utsname u;
    uname(&u);
    char sys_str[64];
    snprintf(sys_str, sizeof(sys_str), "KERNEL: %s [%s]", u.release, u.machine);
    XSetForeground(dpy, gc, col_dim);
    XDrawString(dpy, win, gc, screen_w / 2 - 120, 22, sys_str, strlen(sys_str));

    // Clock
    time_t rawtime;
    struct tm* timeinfo;
    time(&rawtime);
    timeinfo = localtime(&rawtime);
    char time_str[32];
    strftime(time_str, sizeof(time_str), "%H:%M:%S UTC", timeinfo);
    XSetForeground(dpy, gc, col_text);
    XDrawString(dpy, win, gc, screen_w - 140, 22, time_str, strlen(time_str));

    XFlush(dpy);
}

int main(void) {
    dpy = XOpenDisplay(NULL);
    if (!dpy) return 1;

    screen = DefaultScreen(dpy);
    screen_w = DisplayWidth(dpy, screen);

    col_bg = 0x030712;      // Deep obsidian
    col_accent = 0x00F3FF;  // Cyan neon
    col_text = 0xE2F1F8;    // Clean white
    col_dim = 0x547A8F;     // Muted cyan

    XSetWindowAttributes attr;
    attr.override_redirect = True;
    attr.background_pixel = col_bg;

    win = XCreateWindow(dpy, RootWindow(dpy, screen),
                         0, 0, screen_w, 36, 0,
                         DefaultDepth(dpy, screen), InputOutput,
                         DefaultVisual(dpy, screen),
                         CWOverrideRedirect | CWBackPixel, &attr);

    gc = XCreateGC(dpy, win, 0, NULL);
    XMapWindow(dpy, win);

    while (1) {
        draw_hud();
        sleep(1);
    }

    XCloseDisplay(dpy);
    return 0;
}
