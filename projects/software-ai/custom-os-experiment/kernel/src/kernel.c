#include <stdint.h>
#include "../include/vga.h"
#include "../include/idt.h"
#include "../include/timer.h"
#include "../include/keyboard.h"
#include "../include/wm.h"
#include "../include/apps.h"

// IRQ Stubs in Assembly or inline
extern void isr32_wrapper(void);
extern void isr33_wrapper(void);

void isr32_c_handler(void) {
    timer_handler();
}

void isr33_c_handler(void) {
    keyboard_handler();
}

void kmain(uint32_t magic, uint32_t addr) {
    // 1. Initialize Video Graphics
    vga_init();

    // 2. Initialize Interrupt Descriptor Table
    idt_init();

    // Hook IRQ0 (Timer) at interrupt vector 32 (0x20)
    idt_set_gate(32, (uint32_t)isr32_wrapper, 0x08, 0x8E);

    // Hook IRQ1 (Keyboard) at interrupt vector 33 (0x21)
    idt_set_gate(33, (uint32_t)isr33_wrapper, 0x08, 0x8E);

    // 3. Initialize Hardware Drivers
    timer_init(100);       // 100Hz PIT Timer
    keyboard_init();       // PS/2 Keyboard

    // 4. Initialize Window Manager & Applications
    wm_init();
    apps_init();

    // 5. Enable Hardware Interrupts
    __asm__ volatile ("sti");

    // 6. Main Operating System Kernel Loop
    while (1) {
        // Process any queued keyboard characters
        while (keyboard_has_char()) {
            char c = keyboard_getchar();
            apps_process_input(c);
        }

        // Render zero-gravity desktop and active apps
        wm_render();

        // Low-power sleep until next hardware interrupt (Timer or Keyboard)
        __asm__ volatile ("hlt");
    }
}
