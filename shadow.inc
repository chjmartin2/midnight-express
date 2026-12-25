; In the upper half of the DMA segment, keep a CGA-layout sky page.
; Restore and composite sprites off-screen, then copy bounded rectangles.
shadow dw 0
oldobjects times 15 dw 0
oldend dw 0
old_frame dw 0
init_sky:
 cmp byte [video],5
 jb .legacy
 mov ax,es
 mov [shadow],ax
 mov si,titlepic
 xor di,di
 mov cx,16000
 rep movsw
 jmp .reset
.legacy:
 cmp byte [video],3
 jne .sky
 ; The next video_full will present the composed page in one pass.
 mov byte [rgb_pending],1
.sky:
 mov si,sky
 call full
 push es
 mov ax,[fx_seg]
 add ax,800h
 mov [shadow],ax
 mov es,ax
 mov si,sky
 call full
 pop es
.reset:
 mov word [oldend],oldobjects
 mov word [shown_energy],-1
 mov word [shown_magic],-1
 mov word [shown_hits],-1
 mov word [shown_points],-1
 mov word [shown_time],-1
 mov word [shown_house],-1
 jmp show_best
remember:
 mov [bp],di
 mov [bp+2],bx
 mov [bp+4],dx
 add bp,6
 push bp
 call restore
 pop bp
 ret
flush:
 ; The sleigh is first in the old list. Send the union only once.
 ; The shadow already contains the final composited image, so other
 ; moving objects still restore every pixel where they cross it.
 mov si,oldobjects
 mov di,[px]
 mov bx,[py]
 mov dx,1612h
 cmp si,[oldend]
 jae .sleigh
 mov ax,[si]
 sub ax,di
 jns .x
 neg ax
 mov di,[si]
.x:
 add dl,al
 mov ax,[si+2]
 sub ax,bx
 jns .y
 neg ax
 mov bx,[si+2]
.y:
 add dh,al
 add si,6
 cmp dx,1612h
 jne .sleigh
 mov ax,[frame]
 xor ax,[old_frame]
 test al,4
 jz .loop
.sleigh:
 call present
.loop:
 cmp si,[oldend]
 jae .current
 mov di,[si]
 mov bx,[si+2]
 mov dx,[si+4]
 call present
 add si,6
 jmp .loop
.current:
 mov di,[canex]
 cmp di,75
 ja .gifts
 mov bx,[cy]
 mov dx,1005h
 call present
.gifts:
 mov si,boxes
.each:
 cmp word [si+6],0
 je .skip
 mov di,[si]
 mov bx,[si+2]
 mov dx,0a04h
 call present
.skip:
 add si,8
 cmp si,delay
 jb .each
 ret

present:
 cmp byte [video],5
 jb .legacy
 jmp output_rect
.legacy:
 push di
 push bx
 push dx
 push si
 push ds
 shl bx,1
 add di,[rows+bx]
 mov ds,[shadow]
 xor bx,bx
 mov bl,dl
.row:
 mov si,di
 mov cx,bx
 shr cx,1
 rep movsw
 jnc .even
 movsb
.even:
 sub di,bx
 xor di,2000h
 test di,2000h
 jnz .odd
 add di,80
.odd:
 dec dh
 jnz .row
 pop ds
 pop si
 pop dx
 pop bx
 pop di
 jmp output_rect
