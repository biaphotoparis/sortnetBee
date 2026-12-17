/* sortnetBee: the variant's code, embedded as bytes and never read as source (build.sh copies the one file of the
   task to <output>/code.txt and assembles this file from <output>). sn_code to sn_code_end: those bytes, unchanged. */
    .section .rodata
    .globl sn_code
    .globl sn_code_end
    .balign 16
sn_code:
    .incbin "code.txt"
sn_code_end:
    .byte 0
    .section .note.GNU-stack,"",@progbits
