; Private emulator diagnostic. Count separate single-cycle transfers.
cpu 8086
bits 16
org 100h
jmp begin
ticks dw 0
%include "audio.inc"
namefile db 'AUDIO.LOG',0
status db 'DSP -   DMA ----   OPL -',13,10
statuslen equ $-status
begin:
 mov ax,cs
 add ax,1000h
 mov [music_seg],ax
 add ax,1fffh
 and ax,0f000h
 mov [fx_seg],ax
 call audio_init
 cmp byte [active],1
 jne .fm
 mov byte [status+4],'+'
 xor si,si
.test:
 mov byte [completed],0
 mov bx,si
 call sound
 mov ah,0
 int 1ah
 mov di,dx
.wait:
 hlt
 cmp byte [completed],0
 jne .ok
 mov ah,0
 int 1ah
 sub dx,di
 cmp dx,20
 jb .wait
 jmp .next
.ok:
 mov byte [status+12+si],'+'
.next:
 inc si
 cmp si,4
 jb .test
.fm:
 mov ax,6004h
 call opl
 mov ax,8004h
 call opl
 in al,dx
 test al,0e0h
 jnz .done
 mov ax,0ff02h
 call opl
 mov ax,2104h
 call opl
 mov cx,400
.timer:
 in al,dx
 loop .timer
 and al,0e0h
 cmp al,0c0h
 jne .done
 mov byte [status+23],'+'
.done:
 mov ax,6004h
 call opl
 mov ax,8004h
 call opl
 call audio_stop
 mov dx,namefile
 xor cx,cx
 mov ah,3ch
 int 21h
 mov bx,ax
 mov dx,status
 mov cx,statuslen
 mov ah,40h
 int 21h
 mov ax,4c00h
 int 21h
