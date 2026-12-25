#include "../include/vga.h"
#include "../include/io.h"

static volatile uint16_t* const VGA_MEMORY = (uint16_t*)0xB8000;
static uint16_t backbuffer[VGA_WIDTH * VGA_HEIGHT];

static int cursor_x = 0;
static int cursor_y = 0;

void vga_init(void) {
    vga_clear();
    vga_flush();
}

void vga_clear(void) {
    uint16_t blank = vga_entry(' ', vga_entry_color(VGA_COLOR_WHITE, VGA_COLOR_BLACK));
    for (int i = 0; i < VGA_WIDTH * VGA_HEIGHT; i++) {
        backbuffer[i] = blank;
    }
    cursor_x = 0;
    cursor_y = 0;
}

void vga_putc(char c, uint8_t color) {
    if (c == '\n') {
        cursor_x = 0;
        cursor_y++;
    } else if (c == '\r') {
        cursor_x = 0;
    } else if (c == '\b') {
        if (cursor_x > 0) {
            cursor_x--;
            backbuffer[cursor_y * VGA_WIDTH + cursor_x] = vga_entry(' ', color);
        }
    } else {
        if (cursor_x < VGA_WIDTH && cursor_y < VGA_HEIGHT) {
            backbuffer[cursor_y * VGA_WIDTH + cursor_x] = vga_entry((unsigned char)c, color);
            cursor_x++;
        }
    }

    if (cursor_x >= VGA_WIDTH) {
        cursor_x = 0;
        cursor_y++;
    }

    // Scroll
    if (cursor_y >= VGA_HEIGHT) {
        for (int y = 1; y < VGA_HEIGHT; y++) {
            for (int x = 0; x < VGA_WIDTH; x++) {
                backbuffer[(y - 1) * VGA_WIDTH + x] = backbuffer[y * VGA_WIDTH + x];
            }
        }
        uint16_t blank = vga_entry(' ', color);
        for (int x = 0; x < VGA_WIDTH; x++) {
            backbuffer[(VGA_HEIGHT - 1) * VGA_WIDTH + x] = blank;
        }
        cursor_y = VGA_HEIGHT - 1;
    }
}

void vga_puts(const char* str, uint8_t color) {
    while (*str) {
        vga_putc(*str++, color);
    }
}

void vga_puts_at(int x, int y, const char* str, uint8_t color) {
    if (y < 0 || y >= VGA_HEIGHT) return;
    int idx = y * VGA_WIDTH + x;
    while (*str && x < VGA_WIDTH) {
        if (x >= 0) {
            backbuffer[idx] = vga_entry((unsigned char)*str, color);
        }
        str++;
        x++;
        idx++;
    }
}

void vga_fill_rect(int x, int y, int w, int h, char ch, uint8_t color) {
    for (int row = y; row < y + h; row++) {
        if (row < 0 || row >= VGA_HEIGHT) continue;
        for (int col = x; col < x + w; col++) {
            if (col < 0 || col >= VGA_WIDTH) continue;
            backbuffer[row * VGA_WIDTH + col] = vga_entry((unsigned char)ch, color);
        }
    }
}

void vga_draw_box(int x, int y, int w, int h, uint8_t color, const char* title) {
    if (w < 2 || h < 2) return;

    // Corners & horizontal lines
    for (int col = x + 1; col < x + w - 1; col++) {
        if (col >= 0 && col < VGA_WIDTH) {
            if (y >= 0 && y < VGA_HEIGHT) backbuffer[y * VGA_WIDTH + col] = vga_entry(196, color);     // ─
            if (y + h - 1 >= 0 && y + h - 1 < VGA_HEIGHT) backbuffer[(y + h - 1) * VGA_WIDTH + col] = vga_entry(196, color);
        }
    }
    // Vertical lines
    for (int row = y + 1; row < y + h - 1; row++) {
        if (row >= 0 && row < VGA_HEIGHT) {
            if (x >= 0 && x < VGA_WIDTH) backbuffer[row * VGA_WIDTH + x] = vga_entry(179, color);     // │
            if (x + w - 1 >= 0 && x + w - 1 < VGA_WIDTH) backbuffer[row * VGA_WIDTH + (x + w - 1)] = vga_entry(179, color);
        }
    }

    // Corners: ┌ ┐ └ ┘
    if (x >= 0 && x < VGA_WIDTH && y >= 0 && y < VGA_HEIGHT)
        backbuffer[y * VGA_WIDTH + x] = vga_entry(218, color);
    if (x + w - 1 >= 0 && x + w - 1 < VGA_WIDTH && y >= 0 && y < VGA_HEIGHT)
        backbuffer[y * VGA_WIDTH + (x + w - 1)] = vga_entry(191, color);
    if (x >= 0 && x < VGA_WIDTH && y + h - 1 >= 0 && y + h - 1 < VGA_HEIGHT)
        backbuffer[(y + h - 1) * VGA_WIDTH + x] = vga_entry(192, color);
    if (x + w - 1 >= 0 && x + w - 1 < VGA_WIDTH && y + h - 1 >= 0 && y + h - 1 < VGA_HEIGHT)
        backbuffer[(y + h - 1) * VGA_WIDTH + (x + w - 1)] = vga_entry(217, color);

    // Title
    if (title && title[0] && y >= 0 && y < VGA_HEIGHT) {
        int title_x = x + 2;
        vga_puts_at(title_x, y, "[ ", color);
        title_x += 2;
        vga_puts_at(title_x, y, title, vga_entry_color(VGA_COLOR_WHITE, VGA_COLOR_BLACK));
        title_x += 1;
        while (*title++) title_x++;
        vga_puts_at(title_x - 1, y, " ]", color);
    }
}

void vga_set_cursor(int x, int y) {
    cursor_x = x;
    cursor_y = y;
    uint16_t pos = y * VGA_WIDTH + x;
    outb(0x3D4, 0x0F);
    outb(0x3D5, (uint8_t)(pos & 0xFF));
    outb(0x3D4, 0x0E);
    outb(0x3D5, (uint8_t)((pos >> 8) & 0xFF));
}

void vga_flush(void) {
    for (int i = 0; i < VGA_WIDTH * VGA_HEIGHT; i++) {
        VGA_MEMORY[i] = backbuffer[i];
    }
}
