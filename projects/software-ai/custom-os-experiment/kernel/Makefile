CC = gcc
CFLAGS = -m32 -ffreestanding -fno-builtin -fno-stack-protector -nostdlib -O2 -Wall -Iinclude
AS = nasm
ASFLAGS = -f elf32
LD = ld
LDFLAGS = -m elf_i386 -T linker.ld -nostdlib

OBJ = arch/x86/boot.o \
      arch/x86/interrupts.o \
      src/kernel.o \
      src/vga.o \
      src/idt.o \
      src/timer.o \
      src/keyboard.o \
      src/wm.o \
      src/apps.o

all: ss4_kernel.bin

arch/x86/%.o: arch/x86/%.asm
	$(AS) $(ASFLAGS) $< -o $@

src/%.o: src/%.c
	$(CC) $(CFLAGS) -c $< -o $@

ss4_kernel.bin: $(OBJ) linker.ld
	$(LD) $(LDFLAGS) $(OBJ) -o $@

clean:
	rm -f $(OBJ) ss4_kernel.bin

.PHONY: all clean
