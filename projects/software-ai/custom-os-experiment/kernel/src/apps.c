#include "../include/apps.h"
#include "../include/vga.h"
#include "../include/timer.h"
#include "../include/wm.h"
#include "../include/io.h"

#define SHELL_HISTORY 8
#define SHELL_CMD_MAX 40

static char shell_history[SHELL_HISTORY][SHELL_CMD_MAX];
static int shell_history_count = 0;
static char current_cmd[SHELL_CMD_MAX];
static int cmd_len = 0;

static void cpuid_vendor(char* vendor) {
    uint32_t b, c, d;
    __asm__ volatile (
        "cpuid"
        : "=b"(b), "=c"(c), "=d"(d)
        : "a"(0)
    );
    *(uint32_t*)&vendor[0] = b;
    *(uint32_t*)&vendor[4] = d;
    *(uint32_t*)&vendor[8] = c;
    vendor[12] = '\0';
}

static uint64_t rdtsc(void) {
    uint32_t lo, hi;
    __asm__ volatile ("rdtsc" : "=a"(lo), "=d"(hi));
    return ((uint64_t)hi << 32) | lo;
}

static int strcmp(const char* s1, const char* s2) {
    while (*s1 && (*s1 == *s2)) {
        s1++;
        s2++;
    }
    return *(const unsigned char*)s1 - *(const unsigned char*)s2;
}

static void strcpy(char* dest, const char* src) {
    while ((*dest++ = *src++));
}

static void add_shell_line(const char* line) {
    if (shell_history_count < SHELL_HISTORY) {
        strcpy(shell_history[shell_history_count++], line);
    } else {
        for (int i = 1; i < SHELL_HISTORY; i++) {
            strcpy(shell_history[i - 1], shell_history[i]);
        }
        strcpy(shell_history[SHELL_HISTORY - 1], line);
    }
}

void apps_init(void) {
    add_shell_line("SS4 KERNEL CORE v4.8 [BARE-METAL]");
    add_shell_line("Type 'help' for built-in directives.");
    cmd_len = 0;
    current_cmd[0] = '\0';
}

static void exec_command(const char* cmd) {
    if (strcmp(cmd, "help") == 0) {
        add_shell_line("Commands: sysinfo, thrust,");
        add_shell_line("          clear, reboot, halt");
    } else if (strcmp(cmd, "sysinfo") == 0) {
        char vendor[13];
        cpuid_vendor(vendor);
        add_shell_line("KERNEL: SS4 Multiboot Microkernel");
        add_shell_line("ARCH: x86_64 Compatible IA-32");
        add_shell_line(vendor);
    } else if (strcmp(cmd, "thrust") == 0) {
        wm_apply_impulse(5, -4);
        add_shell_line(">> Thrusters pulsed: Zero-G active");
    } else if (strcmp(cmd, "clear") == 0) {
        shell_history_count = 0;
    } else if (strcmp(cmd, "reboot") == 0) {
        add_shell_line("Rebooting CPU...");
        // 8042 keyboard controller pulse reset line
        uint8_t good = 0x02;
        while (good & 0x02) good = inb(0x64);
        outb(0x64, 0xFE);
    } else if (strcmp(cmd, "halt") == 0) {
        add_shell_line("Halting CPU...");
        __asm__ volatile ("cli; hlt");
    } else {
        add_shell_line("Unknown directive. Type 'help'");
    }
}

void apps_process_input(char c) {
    if (c == '\n') {
        current_cmd[cmd_len] = '\0';
        if (cmd_len > 0) {
            char prompt_buf[SHELL_CMD_MAX];
            prompt_buf[0] = '>'; prompt_buf[1] = ' ';
            strcpy(&prompt_buf[2], current_cmd);
            add_shell_line(prompt_buf);

            exec_command(current_cmd);
            cmd_len = 0;
            current_cmd[0] = '\0';
        }
    } else if (c == '\b') {
        if (cmd_len > 0) {
            cmd_len--;
            current_cmd[cmd_len] = '\0';
        }
    } else if (cmd_len < SHELL_CMD_MAX - 2 && c >= ' ') {
        current_cmd[cmd_len++] = c;
        current_cmd[cmd_len] = '\0';
    }
}

void apps_render_shell(int x, int y, int w, int h) {
    uint8_t text_color = vga_entry_color(VGA_COLOR_LIGHT_GREY, VGA_COLOR_BLACK);
    uint8_t hl_color = vga_entry_color(VGA_COLOR_LIGHT_CYAN, VGA_COLOR_BLACK);

    // Render history
    for (int i = 0; i < shell_history_count && i < h - 2; i++) {
        vga_puts_at(x, y + i, shell_history[i], text_color);
    }

    // Prompt line
    int prompt_y = y + h - 1;
    vga_puts_at(x, prompt_y, "ss4@kernel:~$ ", hl_color);
    vga_puts_at(x + 14, prompt_y, current_cmd, vga_entry_color(VGA_COLOR_WHITE, VGA_COLOR_BLACK));
    vga_putc('_', hl_color); // Blinking block cursor
}

void apps_render_telemetry(int x, int y, int w, int h) {
    uint8_t label_col = vga_entry_color(VGA_COLOR_LIGHT_CYAN, VGA_COLOR_BLACK);
    uint8_t val_col = vga_entry_color(VGA_COLOR_LIGHT_GREEN, VGA_COLOR_BLACK);

    vga_puts_at(x, y, "PIT TICKS: ", label_col);
    uint32_t t = timer_get_ticks();
    char buf[12];
    int idx = 0;
    if (t == 0) buf[idx++] = '0';
    else {
        char temp[12]; int ti = 0;
        while (t > 0) { temp[ti++] = '0' + (t % 10); t /= 10; }
        while (ti > 0) buf[idx++] = temp[--ti];
    }
    buf[idx] = '\0';
    vga_puts_at(x + 11, y, buf, val_col);

    vga_puts_at(x, y + 2, "PHYSICS: 50 Hz TICK", label_col);
    vga_puts_at(x, y + 3, "STACK:   16 KiB BSS", label_col);
    vga_puts_at(x, y + 5, "[STATUS: NOMINAL]", vga_entry_color(VGA_COLOR_WHITE, VGA_COLOR_GREEN));
}

void apps_render_floating_module(int x, int y, int w, int h, int vx, int vy) {
    uint8_t col = vga_entry_color(VGA_COLOR_LIGHT_BROWN, VGA_COLOR_BLACK);
    vga_puts_at(x, y, "DRIFT VELOCITY:", col);

    vga_puts_at(x, y + 1, "VX: ", col);
    vga_puts_at(x + 4, y + 1, vx >= 0 ? "+DRFT" : "-DRFT", vga_entry_color(VGA_COLOR_WHITE, VGA_COLOR_BLACK));

    vga_puts_at(x, y + 2, "VY: ", col);
    vga_puts_at(x + 4, y + 2, vy >= 0 ? "+INERT" : "-INERT", vga_entry_color(VGA_COLOR_WHITE, VGA_COLOR_BLACK));

    vga_puts_at(x, y + 3, "COLLISION: BOUND REBOUND", col);
}
