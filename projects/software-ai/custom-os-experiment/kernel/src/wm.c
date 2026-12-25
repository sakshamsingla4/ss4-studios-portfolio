#include "../include/wm.h"
#include "../include/vga.h"
#include "../include/apps.h"

static struct ss4_window windows[MAX_WINDOWS];
static int active_win_idx = 0;

void wm_init(void) {
    // Window 0: SS4 Command Core (Shell)
    windows[0].id = 0;
    windows[0].title = "SS4 QUANTUM CORE // SHELL";
    windows[0].x = 3;
    windows[0].y = 3;
    windows[0].w = 46;
    windows[0].h = 17;
    windows[0].vx_fp = 0;
    windows[0].vy_fp = 0;
    windows[0].color = vga_entry_color(VGA_COLOR_LIGHT_CYAN, VGA_COLOR_BLACK);
    windows[0].is_active = 1;

    // Window 1: SS4 Telemetry & Radar
    windows[1].id = 1;
    windows[1].title = "ORBITAL TELEMETRY";
    windows[1].x = 51;
    windows[1].y = 3;
    windows[1].w = 26;
    windows[1].h = 10;
    windows[1].vx_fp = 0;
    windows[1].vy_fp = 0;
    windows[1].color = vga_entry_color(VGA_COLOR_LIGHT_GREEN, VGA_COLOR_BLACK);
    windows[1].is_active = 0;

    // Window 2: Zero-Gravity Physics Object
    windows[2].id = 2;
    windows[2].title = "ZERO-G FLOAT MODULE";
    windows[2].x = 51;
    windows[2].y = 14;
    windows[2].w = 26;
    windows[2].h = 6;
    windows[2].vx_fp = 35; // Gentle initial drift!
    windows[2].vy_fp = -20;
    windows[2].color = vga_entry_color(VGA_COLOR_LIGHT_BROWN, VGA_COLOR_BLACK);
    windows[2].is_active = 0;
}

void wm_cycle_active(void) {
    windows[active_win_idx].is_active = 0;
    active_win_idx = (active_win_idx + 1) % 3;
    windows[active_win_idx].is_active = 1;
}

struct ss4_window* wm_get_active(void) {
    return &windows[active_win_idx];
}

void wm_apply_impulse(int fx, int fy) {
    // Apply thrust to currently active or floating window
    windows[2].vx_fp += fx * 25;
    windows[2].vy_fp += fy * 25;
}

void wm_update_physics(void) {
    // Update floating window 2
    struct ss4_window* w = &windows[2];

    w->x += (w->vx_fp / 100);
    w->y += (w->vy_fp / 100);

    // Friction decay in zero-g vacuum
    w->vx_fp = (w->vx_fp * 98) / 100;
    w->vy_fp = (w->vy_fp * 98) / 100;

    // Keep minimum drift
    if (w->vx_fp > -5 && w->vx_fp < 5) w->vx_fp = (w->vx_fp >= 0) ? 12 : -12;
    if (w->vy_fp > -5 && w->vy_fp < 5) w->vy_fp = (w->vy_fp >= 0) ? 8 : -8;

    // Boundaries reflection (bounce off screen edges!)
    if (w->x <= 1) {
        w->x = 1;
        w->vx_fp = -w->vx_fp;
    }
    if (w->x + w->w >= VGA_WIDTH - 1) {
        w->x = VGA_WIDTH - 1 - w->w;
        w->vx_fp = -w->vx_fp;
    }
    if (w->y <= 2) {
        w->y = 2;
        w->vy_fp = -w->vy_fp;
    }
    if (w->y + w->h >= VGA_HEIGHT - 2) {
        w->y = VGA_HEIGHT - 2 - w->h;
        w->vy_fp = -w->vy_fp;
    }
}

void wm_render(void) {
    vga_clear();

    // Top Status Bar
    uint8_t bar_color = vga_entry_color(VGA_COLOR_WHITE, VGA_COLOR_BLUE);
    vga_fill_rect(0, 0, VGA_WIDTH, 1, ' ', bar_color);
    vga_puts_at(2, 0, "SS4 STUDIOS OS // BARE-METAL KERNEL [x86_64/IA-32]", bar_color);
    vga_puts_at(56, 0, "[ZERO-G: ACTIVE]", bar_color);

    // Render Windows
    for (int i = 0; i < 3; i++) {
        struct ss4_window* win = &windows[i];
        uint8_t border_color = win->is_active ? 
            vga_entry_color(VGA_COLOR_LIGHT_CYAN, VGA_COLOR_BLACK) : 
            vga_entry_color(VGA_COLOR_DARK_GREY, VGA_COLOR_BLACK);

        vga_draw_box(win->x, win->y, win->w, win->h, border_color, win->title);
    }

    // Render App Contents inside Windows
    apps_render_shell(windows[0].x + 2, windows[0].y + 2, windows[0].w - 4, windows[0].h - 3);
    apps_render_telemetry(windows[1].x + 2, windows[1].y + 2, windows[1].w - 4, windows[1].h - 3);
    apps_render_floating_module(windows[2].x + 2, windows[2].y + 2, windows[2].w - 4, windows[2].h - 3, windows[2].vx_fp, windows[2].vy_fp);

    // Bottom Navigation Bar
    uint8_t bottom_color = vga_entry_color(VGA_COLOR_LIGHT_CYAN, VGA_COLOR_BLACK);
    vga_fill_rect(0, VGA_HEIGHT - 1, VGA_WIDTH, 1, ' ', bottom_color);
    vga_puts_at(2, VGA_HEIGHT - 1, "[TAB]: Cycle Window  |  [ARROWS]: Fire Zero-G Thrusters  |  [ENTER]: Exec", bottom_color);

    vga_flush();
}
