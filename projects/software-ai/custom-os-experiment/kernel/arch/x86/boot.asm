; ========================================================
; SS4 Studios Custom OS - x86 Bare-Metal Multiboot Kernel
; Architecture: x86 / Multiboot 1 compliant
; ========================================================

[BITS 32]

MBALIGN  equ 1 << 0             ; Align loaded modules on page boundaries
MEMINFO  equ 1 << 1             ; Provide memory map
FLAGS    equ MBALIGN | MEMINFO  ; Multiboot 'flag' field
MAGIC    equ 0x1BADB002         ; 'magic number' lets bootloader find header
CHECKSUM equ -(MAGIC + FLAGS)   ; Checksum of above to prove we are multiboot

section .multiboot
align 4
    dd MAGIC
    dd FLAGS
    dd CHECKSUM

section .bss
align 16
stack_bottom:
    resb 16384                  ; 16 KiB kernel stack
stack_top:

section .text
global _start
extern kmain

_start:
    ; Set up kernel stack pointer
    mov esp, stack_top

    ; Reset EFLAGS
    push 0
    popf

    ; Push Multiboot magic & info structure passed by GRUB / QEMU
    push ebx                    ; Multiboot info pointer
    push eax                    ; Multiboot magic value (0x2BADB002)

    ; Call kernel main C entrypoint
    call kmain

    ; If kmain returns, halt CPU
.hang:
    cli
    hlt
    jmp .hang
