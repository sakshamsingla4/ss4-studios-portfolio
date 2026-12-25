#ifndef SS4_APPS_H
#define SS4_APPS_H

#include <stdint.h>

void apps_init(void);
void apps_process_input(char c);
void apps_render_shell(int x, int y, int w, int h);
void apps_render_telemetry(int x, int y, int w, int h);
void apps_render_floating_module(int x, int y, int w, int h, int vx, int vy);

#endif
