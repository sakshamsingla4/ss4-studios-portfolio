#ifndef SS4_TIMER_H
#define SS4_TIMER_H

#include <stdint.h>

void timer_init(uint32_t freq_hz);
uint32_t timer_get_ticks(void);
void timer_handler(void);

#endif
