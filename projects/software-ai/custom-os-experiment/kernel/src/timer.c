#include "../include/timer.h"
#include "../include/io.h"
#include "../include/wm.h"

static volatile uint32_t ticks = 0;

void timer_init(uint32_t freq_hz) {
    uint32_t divisor = 1193180 / freq_hz;
    outb(0x43, 0x36);
    outb(0x40, (uint8_t)(divisor & 0xFF));
    outb(0x40, (uint8_t)((divisor >> 8) & 0xFF));
}

uint32_t timer_get_ticks(void) {
    return ticks;
}

void timer_handler(void) {
    ticks++;
    // End of Interrupt to PIC
    outb(0x20, 0x20);

    // Update zero-gravity physics every 2 ticks (50Hz physics update)
    if (ticks % 2 == 0) {
        wm_update_physics();
    }
}
