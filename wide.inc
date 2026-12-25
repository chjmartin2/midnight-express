; Planar modes use packed RGBI in RAM, 160 bytes per line. Physics uses
; the original four-dot horizontal units. Each one addresses two words'
; worth of mask and color data, with four independent 4-bit colors.
%include "build/wide.inc"
art_seg dw 0
wide_x dw 0
wide_title db 'TITLE.320',0
wide_sky db 'SKY.320',0
wide_bank db 'ART.320',0
wide_error db 'Check TITLE.320, SKY.320 and ART.320 in the game directory.',13,10,'$'
wide_memory db '320 graphics with optional music need more free memory.',13,10,'$'
; Neither planar mode needs the two 256-byte CGA color maps.
wide_rows equ rgb_table

; The game never switches adapters mid-run. After setup the native
; background replaces the embedded narrow title and part of its art.
; Use the idle song segment for the sprite bank on effects-only disks.
wide_load:
 mov di,wide_rows
 xor ax,ax
 mov cx,200
.rows:
 mov [di],ax
 add di,2
 add ax,160
 loop .rows
 mov ax,[music_seg]
 cmp word [track_len],0
 je .bank
 mov ax,[fx_seg]
 add ax,1000h
 mov bx,ax
 add bx,(W_BYTES+15)/16
 cmp bx,[2]
 jbe .bank
 mov dx,wide_memory
 jmp wide_fail
.bank:
 mov [art_seg],ax
 mov dx,wide_bank
 mov cx,W_BYTES
 call wide_read
 mov ax,cs
 add ax,(titlepic-$$+100h)/16
 mov dx,wide_sky
 mov cx,32000
 call wide_read
 mov ax,[fx_seg]
 add ax,400h
 mov dx,wide_title
 mov cx,32000
 jmp wide_read

wide_fail:
 push dx
 call audio_stop
 pop dx
 mov ah,9
 int 21h
 mov ax,4c01h
 int 21h

wide_read:
 push ds
 push ax
 mov ax,3d00h
 int 21h
 pop ds
 jc .error
 mov bx,ax
 xor dx,dx
 inc cx
 mov ah,3fh
 int 21h
 pushf
 push ax
 mov ah,3eh
 int 21h
 pop ax
 popf
 pop ds
 jc .bad
 dec cx
 cmp ax,cx
 jne .bad
 ret
.error:
 pop ds
.bad:
 mov dx,wide_error
 jmp wide_fail

; One ColorPlus byte per plane, from four independent packed pixels.
; BH holds the page of the first nibble table.
pack_plus:
 push dx
 lodsw
 mov bl,al
 mov dl,[cs:bx]
 mov dh,[cs:bx+512]
 mov bl,ah
 or dl,[cs:bx+256]
 or dh,[cs:bx+768]
 mov ax,dx
 pop dx
 ret

wide_restore:
 mov ax,184
 sub ax,bx
 jbe .done
 cmp al,dh
 jae .ok
 mov dh,al
.ok:
 push ds
 shl bx,1
 shl di,1
 add di,[wide_rows+bx]
 mov si,titlepic
 add si,di
 mov al,80
 sub al,dl
 jmp wide_copy_rows
.done:
 ret

; SI is a label in the 160 bank. The native bank follows the same order,
; at exactly twice the byte stride, starting with sleigh frame zero.
wide_art_copy:
 push ds
 sub si,s0
 shl si,1
 shl bx,1
 shl di,1
 add di,[wide_rows+bx]
 mov ds,[art_seg]
wide_copy_rows:
 xor ah,ah
 shl ax,1
 mov bp,ax
 xor bx,bx
 mov bl,dl
.row:
 mov cx,bx
 rep movsw
 add si,bp
 sub di,bx
 sub di,bx
 add di,160
 dec dh
 jnz .row
 pop ds
 ret

wide_masked:
 push ds
 sub si,s0
 shl si,1
 shl di,1
 shl bx,1
 add di,[wide_rows+bx]
 mov al,dh
 mul dl
 shl ax,1
 mov bp,ax
 add bp,si
 xor bx,bx
 mov bl,dl
 mov ds,[art_seg]
.row:
 mov cx,bx
.dot4:
 mov ax,[es:di]
 and ax,[ds:bp]
 or ax,[si]
 stosw
 add bp,2
 add si,2
 loop .dot4
 sub di,bx
 sub di,bx
 add di,160
 dec dh
 jnz .row
 pop ds
 ret

wide_gauge:
 mov bx,ax
 mov al,0cch
 cmp bx,8
 jbe .ready
 mov al,0aah
 cmp dl,0bbh
 je .ready
 mov al,0ddh
.ready:
 mov ah,6
 shl di,1
 add di,1600
.row:
 mov cx,bx
 rep stosb
 mov cx,32
 sub cx,bx
 push ax
 xor al,al
 rep stosb
 pop ax
 add di,128
 dec ah
 jnz .row
 ret

wide_sun:
 push ds
 mov bp,[sun_rows]
 mov bx,102
 sub bx,bp
 shl bx,1
 mov di,[wide_rows+bx]
 mov ax,82
 sub ax,bp
 mov cx,64
 mul cx
 mov si,W_SUN
 add si,ax
 mov ds,[art_seg]
.row:
 mov al,[si]
 mov ah,al
 mov cx,24
 rep stosw
 mov cx,32
 rep movsw
 mov cx,24
 rep stosw
 dec bp
 jnz .row
 pop ds
 ret
