#include "../include/keyboard.h"
#include "../include/io.h"
#include "../include/wm.h"
#include "../include/apps.h"

#define KBD_BUF_SIZE 64
static char kbd_buffer[KBD_BUF_SIZE];
static int buf_head = 0;
static int buf_tail = 0;

static const char scancode_ascii[128] = {
    0,  27, '1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', '=', '\b',
    '\t', 'q', 'w', 'e', 'r', 't', 'y', 'u', 'i', 'o', 'p', '[', ']', '\n',
    0, // Control
    'a', 's', 'd', 'f', 'g', 'h', 'j', 'k', 'l', ';', '\'', '`',
    0, // Left Shift
    '\\', 'z', 'x', 'c', 'v', 'b', 'n', 'm', ',', '.', '/',
    0, // Right Shift
    '*',
    0, // Alt
    ' ', // Space
    0, // CapsLock
};

void keyboard_init(void) {
    buf_head = 0;
    buf_tail = 0;
}

int keyboard_has_char(void) {
    return (buf_head != buf_tail);
}

char keyboard_getchar(void) {
    if (buf_head == buf_tail) return 0;
    char c = kbd_buffer[buf_tail];
    buf_tail = (buf_tail + 1) % KBD_BUF_SIZE;
    return c;
}

void keyboard_handler(void) {
    uint8_t scancode = inb(0x60);
    outb(0x20, 0x20); // EOI

    // Ignore key releases (high bit set)
    if (scancode & 0x80) {
        return;
    }

    // Arrow keys / zero-g thrust controls
    if (scancode == 0x48) { // Up
        wm_apply_impulse(0, -2);
        return;
    } else if (scancode == 0x50) { // Down
        wm_apply_impulse(0, 2);
        return;
    } else if (scancode == 0x4B) { // Left
        wm_apply_impulse(-3, 0);
        return;
    } else if (scancode == 0x4D) { // Right
        wm_apply_impulse(3, 0);
        return;
    } else if (scancode == 0x0F) { // Tab: cycle active window
        wm_cycle_active();
        return;
    }

    if (scancode < 128) {
        char c = scancode_ascii[scancode];
        if (c) {
            int next_head = (buf_head + 1) % KBD_BUF_SIZE;
            if (next_head != buf_tail) {
                kbd_buffer[buf_head] = c;
                buf_head = next_head;
            }
        }
    }
}
