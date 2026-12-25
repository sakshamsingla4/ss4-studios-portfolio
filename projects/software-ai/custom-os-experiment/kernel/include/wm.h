#ifndef SS4_WM_H
#define SS4_WM_H

#include <stdint.h>

#define MAX_WINDOWS 4

struct ss4_window {
    int id;
    const char* title;
    int x;          // Integer cell position
    int y;
    int w;
    int h;
    int vx_fp;      // Fixed-point velocity (* 100)
    int vy_fp;
    uint8_t color;
    int is_active;
};

void wm_init(void);
void wm_update_physics(void);
void wm_apply_impulse(int fx, int fy);
void wm_cycle_active(void);
void wm_render(void);
struct ss4_window* wm_get_active(void);

#endif
