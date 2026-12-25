[BITS 32]

global isr32_wrapper
global isr33_wrapper
extern isr32_c_handler
extern isr33_c_handler

isr32_wrapper:
    pusha
    cld
    call isr32_c_handler
    popa
    iretd

isr33_wrapper:
    pusha
    cld
    call isr33_c_handler
    popa
    iretd
