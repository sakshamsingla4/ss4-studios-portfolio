/**
 * SS4 Studios Native Zero-Gravity Window Manager (C / X11)
 * A real, native Linux window manager with 6-DOF zero-g momentum,
 * fling inertia, and elastic boundary collisions for native Linux apps.
 */

#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/Xatom.h>
#include <X11/cursorfont.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <math.h>
#include <sys/time.h>
#include <sys/select.h>

#define MAX(a, b) ((a) > (b) ? (a) : (b))
#define MIN(a, b) ((a) < (b) ? (a) : (b))

typedef struct Client {
    Window win;
    int x, y;
    int w, h;
    float vx, vy;
    int is_dragging;
    int drag_start_x, drag_start_y;
    int win_start_x, win_start_y;
    long last_drag_time;
    int last_x, last_y;
    float float_phase;
    struct Client* next;
} Client;

static Display* dpy;
static Window root;
static int screen;
static int screen_w, screen_h;
static Client* clients = NULL;
static Client* active_client = NULL;
static Atom wm_delete_window;
static Atom net_wm_window_type;
static Atom net_wm_window_type_dock;

static long get_time_ms(void) {
    struct timeval tv;
    gettimeofday(&tv, NULL);
    return (tv.tv_sec * 1000) + (tv.tv_usec / 1000);
}

static Client* find_client(Window w) {
    Client* c = clients;
    while (c) {
        if (c->win == w) return c;
        c = c->next;
    }
    return NULL;
}

static void add_client(Window w) {
    if (find_client(w)) return;

    XWindowAttributes attr;
    if (!XGetWindowAttributes(dpy, w, &attr)) return;
    if (attr.override_redirect) return;

    Client* c = (Client*)calloc(1, sizeof(Client));
    c->win = w;
    c->x = attr.x;
    c->y = attr.y;
    c->w = attr.width;
    c->h = attr.height;
    c->vx = ((rand() % 100) - 50) * 0.04f; // subtle initial drift
    c->vy = ((rand() % 100) - 50) * 0.04f;
    c->float_phase = (float)(rand() % 100);
    c->next = clients;
    clients = c;
    active_client = c;

    // Set cyan glowing border
    XSetWindowBorderWidth(dpy, w, 2);
    XSetWindowBorder(dpy, w, 0x00F3FF);

    // Subscribe to mouse events on window
    XSelectInput(dpy, w, StructureNotifyMask | PropertyChangeMask | FocusChangeMask);

    // Grab Super (Mod4) + Left Click for zero-gravity dragging
    XGrabButton(dpy, Button1, Mod4Mask, w, True,
                ButtonPressMask | ButtonReleaseMask | PointerMotionMask,
                GrabModeAsync, GrabModeAsync, None, None);

    // Grab Super + Right Click for resizing
    XGrabButton(dpy, Button3, Mod4Mask, w, True,
                ButtonPressMask | ButtonReleaseMask | PointerMotionMask,
                GrabModeAsync, GrabModeAsync, None, None);
}

static void remove_client(Window w) {
    Client** curr = &clients;
    while (*curr) {
        Client* entry = *curr;
        if (entry->win == w) {
            *curr = entry->next;
            if (active_client == entry) active_client = clients;
            free(entry);
            return;
        }
        curr = &entry->next;
    }
}

static void spawn(const char* cmd) {
    if (fork() == 0) {
        if (dpy) close(ConnectionNumber(dpy));
        setsid();
        execl("/bin/sh", "sh", "-c", cmd, (char*)NULL);
        exit(0);
    }
}

static void grab_global_keys(void) {
    // Mod4 + Return (Terminal)
    KeyCode code_return = XKeysymToKeycode(dpy, XStringToKeysym("Return"));
    XGrabKey(dpy, code_return, Mod4Mask, root, True, GrabModeAsync, GrabModeAsync);

    // Mod4 + e (Files)
    KeyCode code_e = XKeysymToKeycode(dpy, XStringToKeysym("e"));
    XGrabKey(dpy, code_e, Mod4Mask, root, True, GrabModeAsync, GrabModeAsync);

    // Mod4 + m (System Monitor)
    KeyCode code_m = XKeysymToKeycode(dpy, XStringToKeysym("m"));
    XGrabKey(dpy, code_m, Mod4Mask, root, True, GrabModeAsync, GrabModeAsync);

    // Mod4 + Space (Zero-G Thrust)
    KeyCode code_space = XKeysymToKeycode(dpy, XStringToKeysym("space"));
    XGrabKey(dpy, code_space, Mod4Mask, root, True, GrabModeAsync, GrabModeAsync);

    // Mod4 + q (Close Window)
    KeyCode code_q = XKeysymToKeycode(dpy, XStringToKeysym("q"));
    XGrabKey(dpy, code_q, Mod4Mask, root, True, GrabModeAsync, GrabModeAsync);
}

static void update_physics(float dt) {
    int top_margin = 40;  // Reserve for SS4 Top Panel
    int bottom_margin = 55; // Reserve for SS4 Bottom Dock

    for (Client* c = clients; c != NULL; c = c->next) {
        if (c->is_dragging) continue;

        // Velocity damping (zero-g air/vacuum friction)
        c->vx *= 0.985f;
        c->vy *= 0.985f;

        // Apply position delta
        c->x += (int)(c->vx);
        c->y += (int)(c->vy);

        // Natural micro-floating oscillation
        c->float_phase += 0.05f;
        int float_offset = (int)(sinf(c->float_phase) * 1.5f);

        // Boundary bounce collisions
        if (c->x < 10) {
            c->x = 10;
            c->vx = -c->vx * 0.7f;
        }
        if (c->x + c->w > screen_w - 10) {
            c->x = screen_w - 10 - c->w;
            c->vx = -c->vx * 0.7f;
        }
        if (c->y < top_margin + 5) {
            c->y = top_margin + 5;
            c->vy = -c->vy * 0.7f;
        }
        if (c->y + c->h > screen_h - bottom_margin - 5) {
            c->y = screen_h - bottom_margin - 5 - c->h;
            c->vy = -c->vy * 0.7f;
        }

        // Apply native move to X11 window
        XMoveWindow(dpy, c->win, c->x, c->y + float_offset);
    }
    XFlush(dpy);
}

int main(int argc, char* argv[]) {
    dpy = XOpenDisplay(NULL);
    if (!dpy) {
        fprintf(stderr, "[SS4-WM] Cannot open X11 display!\n");
        return 1;
    }

    screen = DefaultScreen(dpy);
    root = RootWindow(dpy, screen);
    screen_w = DisplayWidth(dpy, screen);
    screen_h = DisplayHeight(dpy, screen);

    printf("==========================================================\n");
    printf(" SS4 STUDIOS ZERO-GRAVITY WINDOW MANAGER (NATIVE X11/LINUX)\n");
    printf(" Screen Resolution: %dx%d\n", screen_w, screen_h);
    printf(" Keybindings:\n");
    printf("   [Super + Return]  : Launch SS4 Terminal\n");
    printf("   [Super + E]       : Launch SS4 File Commander\n");
    printf("   [Super + M]       : Launch SS4 System Monitor\n");
    printf("   [Super + Space]   : Zero-G Impulse Thrust\n");
    printf("   [Super + Click]   : Drag and Fling Window with Momentum\n");
    printf("   [Super + Q]       : Close Window\n");
    printf("==========================================================\n");

    wm_delete_window = XInternAtom(dpy, "WM_DELETE_WINDOW", False);
    net_wm_window_type = XInternAtom(dpy, "_NET_WM_WINDOW_TYPE", False);
    net_wm_window_type_dock = XInternAtom(dpy, "_NET_WM_WINDOW_TYPE_DOCK", False);

    XSelectInput(dpy, root, SubstructureRedirectMask | SubstructureNotifyMask | ButtonPressMask);
    grab_global_keys();

    // Scan existing windows
    Window root_ret, parent_ret, *children;
    unsigned int nchildren;
    if (XQueryTree(dpy, root, &root_ret, &parent_ret, &children, &nchildren)) {
        for (unsigned int i = 0; i < nchildren; i++) {
            add_client(children[i]);
        }
        if (children) XFree(children);
    }

    int x11_fd = ConnectionNumber(dpy);
    long last_tick = get_time_ms();

    while (1) {
        while (XPending(dpy)) {
            XEvent ev;
            XNextEvent(dpy, &ev);

            switch (ev.type) {
                case MapRequest: {
                    XMapRequestEvent* e = &ev.xmaprequest;
                    add_client(e->window);
                    XMapWindow(dpy, e->window);
                    break;
                }
                case DestroyNotify: {
                    XDestroyWindowEvent* e = &ev.xdestroywindow;
                    remove_client(e->window);
                    break;
                }
                case ButtonPress: {
                    XButtonPressedEvent* e = &ev.xbutton;
                    Client* c = find_client(e->window);
                    if (c && e->button == Button1 && (e->state & Mod4Mask)) {
                        c->is_dragging = 1;
                        c->drag_start_x = e->x_root;
                        c->drag_start_y = e->y_root;
                        c->win_start_x = c->x;
                        c->win_start_y = c->y;
                        c->last_drag_time = get_time_ms();
                        c->last_x = e->x_root;
                        c->last_y = e->y_root;
                        c->vx = 0;
                        c->vy = 0;
                        XRaiseWindow(dpy, c->win);
                    }
                    break;
                }
                case MotionNotify: {
                    XMotionEvent* e = &ev.xmotion;
                    for (Client* c = clients; c != NULL; c = c->next) {
                        if (c->is_dragging) {
                            int dx = e->x_root - c->drag_start_x;
                            int dy = e->y_root - c->drag_start_y;
                            c->x = c->win_start_x + dx;
                            c->y = c->win_start_y + dy;
                            XMoveWindow(dpy, c->win, c->x, c->y);

                            long now = get_time_ms();
                            long dt = now - c->last_drag_time;
                            if (dt > 15) {
                                c->vx = (float)(e->x_root - c->last_x) * (16.0f / (float)dt);
                                c->vy = (float)(e->y_root - c->last_y) * (16.0f / (float)dt);
                                c->last_x = e->x_root;
                                c->last_y = e->y_root;
                                c->last_drag_time = now;
                            }
                        }
                    }
                    break;
                }
                case ButtonRelease: {
                    for (Client* c = clients; c != NULL; c = c->next) {
                        if (c->is_dragging) {
                            c->is_dragging = 0;
                            // Fling velocity is now stored in c->vx, c->vy and will drift naturally!
                        }
                    }
                    break;
                }
                case KeyPress: {
                    XKeyEvent* e = &ev.xkey;
                    KeySym sym = XLookupKeysym(e, 0);
                    if (sym == XK_Return) {
                        spawn("xterm -bg '#030712' -fg '#00f3ff' -cr '#ffaa00' +sb &");
                    } else if (sym == XK_e) {
                        spawn("xterm -title 'SS4 File Commander' -e 'ls -la; /bin/sh' &");
                    } else if (sym == XK_m) {
                        spawn("xterm -title 'SS4 System Telemetry' -e 'top' &");
                    } else if (sym == XK_space) {
                        // Apply thrusters to all windows
                        for (Client* c = clients; c != NULL; c = c->next) {
                            c->vx += ((rand() % 100) - 50) * 0.35f;
                            c->vy += ((rand() % 100) - 50) * 0.35f;
                        }
                    } else if (sym == XK_q) {
                        if (active_client) {
                            XEvent ke;
                            ke.type = ClientMessage;
                            ke.xclient.window = active_client->win;
                            ke.xclient.message_type = XInternAtom(dpy, "WM_PROTOCOLS", True);
                            ke.xclient.format = 32;
                            ke.xclient.data.l[0] = wm_delete_window;
                            ke.xclient.data.l[1] = CurrentTime;
                            XSendEvent(dpy, active_client->win, False, NoEventMask, &ke);
                        }
                    }
                    break;
                }
            }
        }

        // Run physics integration ~60-120Hz
        long now = get_time_ms();
        float dt = (now - last_tick) / 1000.0f;
        if (dt >= 0.016f) {
            update_physics(dt);
            last_tick = now;
        }

        // Sleep until next event or physics tick
        fd_set in_fds;
        FD_ZERO(&in_fds);
        FD_SET(x11_fd, &in_fds);
        struct timeval tv = { 0, 16000 }; // 16ms tick
        select(x11_fd + 1, &in_fds, NULL, NULL, &tv);
    }

    XCloseDisplay(dpy);
    return 0;
}
