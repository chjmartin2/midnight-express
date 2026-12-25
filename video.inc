; Work page and title scratch share the DMA segment with a <=16 KiB bank.
screen dw 0b800h
buffered db 0
palette dw 0
rgb_source dw rgb_title
rgb_mirror dw 0
rgb_pending db 0
adapter_seg dw 0b800h
video_init:
 cmp byte [video],5
 jb .unpack_title
 jmp .buffer
.unpack_title:
 mov ax,[fx_seg]
 add ax,0c00h
 mov es,ax
 xor di,di
 mov si,titlepic
 xor cx,cx
.unpack:
 lodsb
 or al,al
 jz .ready
 mov cl,al
 and cl,127
 test al,128
 jz .literal
 lodsb
 rep stosb
 jmp .unpack
.literal:
 rep movsb
 jmp .unpack
.ready:
 mov al,[video]
 cmp al,2
 je .mode
 mov bx,old_table
 cmp al,1
 je .translate
 mov bx,rgb_table
.translate:
 mov [palette],bx
 xor di,di
 mov cx,16000
 call .map
 push ds
 pop es
 mov di,sky
 mov cx,art_end-sky
 call .map
.mode:
 mov al,[video]
 cmp al,2
 jbe .composite
 cmp al,4
 jne .buffer
 mov ax,8
 int 10h
 jmp .title
.buffer:
 mov byte [buffered],1
 mov ax,[fx_seg]
 add ax,400h
 mov [screen],ax
 cmp byte [video],5
 je .ega
 cmp byte [video],6
 je .plus
 ; CGA 80-column half blocks, two scan lines per character, blink off.
 mov ax,3
 int 10h
 mov ax,[fx_seg]
 add ax,0c00h
 mov [rgb_mirror],ax     ; recycle the unpacked title after copying it
 mov dx,3d8h
 mov al,1
 out dx,al
 mov dx,3d4h
 mov si,crtc
 mov cx,5
.reg:
 lodsw
 out dx,ax
 loop .reg
 mov ax,0b800h
 mov es,ax
 xor di,di
 mov ax,0deh
 mov cx,8000
 rep stosw
 ; Keep video gated off through the first complete attribute upload.
 jmp .title
.ega:
 mov ax,0dh
 int 10h
 mov word [adapter_seg],0a000h
 jmp .title
.plus:
 mov ax,4
 int 10h
 mov dx,3ddh
 mov al,10h
 out dx,al
%ifdef PLANAR_TEST
 ; Test the full 32 KiB layout without aliasing ordinary CGA memory.
 mov ax,[art_seg]
 add ax,1000h
 cmp ax,[fx_seg]
 ja .test_buffer
 mov ax,[fx_seg]
 add ax,1000h
.test_buffer:
 mov [adapter_seg],ax
%endif
 jmp .title
.composite:
 mov ax,6
 int 10h
 mov dx,3d8h
 mov al,1ah
 out dx,al
 inc dx
 mov al,0fh
 out dx,al
.title:
 mov es,[screen]
 cmp byte [video],5
 jb .ordinary
 call video_full
 ret
.ordinary:
 push ds
 mov ax,[fx_seg]
 add ax,0c00h
 mov ds,ax
 xor si,si
 call full
 pop ds
 call video_full
 mov word [rgb_source],rgb_field
 ret
.map:
 mov al,[es:di]
 xlatb
 stosb
 loop .map
 ret
crtc dw 7f04h,6406h,7007h,0109h,200ah
video_stop:
 cmp byte [video],6
 jne .mode
 mov dx,3ddh
 xor al,al
 out dx,al
.mode:
 mov ax,3
 int 10h
 ret

video_full:
 cmp byte [video],3
 je rgb_full
 xor bx,bx
 xor di,di
 mov dx,0c850h
 jmp output_rect

; Build a linear RAM image first. For title, restart, resume and sunrise,
; gate video while replacing all 8,000 attributes. Keep sync running.
rgb_full:
 push es
 push ds
 mov es,[rgb_mirror]
 mov bp,[rgb_source]
 mov ds,[screen]
 xor di,di
 mov bx,100
.row:
 mov si,[bp]
 add bp,2
 mov cx,40
 rep movsw
 dec bx
 jnz .row
 push es
 pop ds
 mov es,[cs:adapter_seg]
 xor si,si
 mov di,1
 mov dx,3d8h
 mov al,1
 out dx,al
 mov cx,500
.block:
%rep 16
 movsb
 inc di
%endrep
 loop .block
 mov dx,3dah
 mov cx,0ffffh
.retrace:
 in al,dx
 test al,8
 loopz .retrace
 mov dl,0d8h
 mov al,9
 out dx,al
 pop ds
 pop es
 mov byte [rgb_pending],0
 ret

; Rectangles use the game's byte x, pixel y and height:width.
; The narrow drivers stamp only the moving house spans. If catch-up
; cleared the entire street, RGB must present the cleared gaps too.
video_frame:
 cmp byte [buffered],0
 je .done
 cmp byte [video],3
 jne .wide
 cmp byte [skipped],0
 je .done
 mov bx,140
 xor di,di
 mov dx,2c50h
 jmp output_rect
.wide:
 jmp cached_band
.done:
 ret

output_rect:
 cmp byte [buffered],0
 jne .go
 ret
.go:
 push si
 push ds
 push es
 mov ds,[screen]
 mov es,[cs:adapter_seg]
 cmp byte [cs:video],3
 je .rgb
 shl bx,1
 mov bp,bx
 xor ch,ch
 mov cl,dl
 cmp byte [cs:video],5
 je .ega
 ; ColorPlus has two 16 KiB pages, each using CGA interleave.
 shl di,1
 mov [cs:wide_x],di
 shr di,1
 mov bx,rg_table
.plusrow:
 push di
 add di,[rows+bp]
 mov si,[cs:wide_rows+bp]
 add si,[cs:wide_x]
 push cx
.pluspair:
 call pack_plus
 mov [es:di+4000h],ah
 stosb
 loop .pluspair
 pop cx
 pop di
 add bp,2
 dec dh
 jnz .plusrow
 jmp .done
.rgb:
 cmp byte [cs:rgb_pending],0
 jne .done
 ; Odd first/last rows extend to cover the whole affected cell.
 mov ax,bx
 and ax,1
 add dh,al
 inc dh
 shr dh,1
 and bx,0fffeh
 mov bp,bx
 add bp,[cs:rgb_source]
 mov ax,40
 mul bl
 mov bx,di
 add di,ax
 cmp byte [cs:no_snow],0
 jne .queued
 ; Fast RGB. Enter a straight-line copy at the requested width.
 ; The odd destination byte is the attribute, the even byte stays DEh.
 shl di,1
 inc di
 xor ax,ax
 mov al,dl
 shl ax,1
 mov cx,.fast_end
 sub cx,ax
.fast_row:
 mov si,[bp]
 add si,bx
 push di
 jmp cx
%assign fast_i 0
%rep 80
.fast_store%+fast_i:
 movsb
 inc di
%assign fast_i fast_i+1
%endrep
.fast_end:
 pop di
 add di,160
 add bp,2
 dec dh
 jnz .fast_row
 jmp .done
.queued:
 ; Compare against a packed mirror in RAM, never against live B800h.
 ; Pack only changed attributes as (VRAM offset, value) in its upper half.
 mov es,[cs:rgb_mirror]
 xor ch,ch
 mov cl,dl
.rgbrow:
 mov si,[bp]
 add si,bx
 push bx
 push cx
 push di
 mov bx,[cs:rgb_end]
.compare:
 repe cmpsb
 je .next
 mov al,[si-1]
 mov [es:di-1],al
 mov [es:bx+2],al
 mov ax,di
 shl ax,1
 dec ax
 mov [es:bx],ax
 add bx,3
 jcxz .next
 jmp .compare
.next:
 mov [cs:rgb_end],bx
 ; Reserve a complete row of headroom, even for large overlays.
 cmp bx,16384-3*80
 jbe .space
 call rgb_drain
.space:
 pop di
 pop cx
 pop bx
 add di,80
 add bp,2
 dec dh
 jnz .rgbrow
 cmp byte [cs:rgb_batch],0
 jne .done
 call rgb_drain
 jmp .done
.ega:
 mov ax,di
 and ax,1
 add cx,ax
 inc cx
 shr cx,1
 and di,0fffeh
 mov [cs:ega_x],di
 shr di,1
 mov ax,20
 push dx
 mul bx
 pop dx
 add di,ax
 mov bx,ega_table
 mov ax,0102h
.plane:
 push dx
 push ax
 mov dx,3c4h
 out dx,ax
 pop ax
 pop dx
 push ax
 push dx
 push di
 push bp
.erow:
 mov si,[cs:wide_rows+bp]
 add si,[cs:ega_x]
 add si,[cs:ega_x]
 push cx
 push di
.epair:
 lodsb
 mov bl,al
 mov ah,[cs:bx]
%rep 3
 shl ah,1
 shl ah,1
 lodsb
 mov bl,al
 or ah,[cs:bx]
%endrep
 mov al,ah
 stosb
 loop .epair
 pop di
 pop cx
 add di,40
 add bp,2
 dec dh
 jnz .erow
 pop bp
 pop di
 pop dx
 pop ax
 inc bh
 shl ah,1
 cmp ah,16
 jb .plane
 mov dx,3c4h
 mov ax,0f02h
 out dx,ax
.done:
 pop es
 pop ds
 pop si
 ret
rgb_batch db 0
rgb_end dw 8000

; The CGA status port reports both horizontal and vertical blank on bit 0.
; A fresh active-to-blank edge followed by sustained blank lets us use
; the front porch too. Once sync starts rely only on bit 3. Each burst
; fits in the back porch even if it begins on the last sync scanline.
rgb_drain:
 cmp word [cs:rgb_end],8000
 je .empty
 push ax
 push bx
 push cx
 push dx
 push si
 push di
 push bp
 push ds
 push es
 mov ds,[cs:rgb_mirror]
 mov es,[cs:adapter_seg]
 mov si,8000
 mov bp,[cs:rgb_end]
 mov bx,[cs:ticks]
.restart:
 mov cx,4096
 mov dx,3dah
.wait:
 in al,dx
 test al,8
 jnz .sync
 cmp bx,[cs:ticks]
 jne .audio
 test al,1
 jnz .later
 ; Confirm active with interrupts masked. An IRQ must never let a late
 ; blank look like the beginning of a new one.
 cli
 in al,dx
 test al,1
 jnz .skip
 push cx
 mov cx,24
.rise:
 in al,dx
 test al,1
 loopz .rise
 jz .miss
 mov cx,24
.long:
 in al,dx
 test al,1
 loopnz .long
 jz .miss
 pop cx
 ; Limit IRQ latency even if a clone never asserts vertical sync.
 mov cx,9
 jmp .burst
.miss:
 pop cx
.skip:
 sti
.later:
 loop .wait
 ; Non-responsive adapter: gate video for the outstanding stores.
 mov dl,0d8h
 mov al,1
 out dx,al
.blind:
 lodsw
 xchg ax,di
 movsb
 cmp si,bp
 jb .blind
 mov al,9
 out dx,al
 jmp .finish
.audio:
 push cx
 mov bx,[cs:ticks]
 push ds
 push cs
 pop ds
 push bx
 push si
 push bp
 call service
 pop bp
 pop si
 pop bx
 pop ds
 pop cx
 mov dx,3dah
 jmp .later
.sync:
 cli
 mov cx,1
 in al,dx
 test al,8
 jz .resume
.burst:
 mov ax,bp
 sub ax,si
 cmp ax,48
 jb .tail
%assign snow_i 0
%rep 16
 lodsw
 xchg ax,di
.snow_store%+snow_i:
 movsb
%assign snow_i snow_i+1
%endrep
 cmp si,bp
 jae .sent
 dec cx
 jz .resume
 in al,dx
 test al,8
 jnz .sync
 test al,1
 jnz .burst
.resume:
 sti
 jmp .restart
.tail:
 lodsw
 xchg ax,di
.snow_tail:
 movsb
 cmp si,bp
 jb .tail
.sent:
 sti
.finish:
 mov word [cs:rgb_end],8000
 pop es
 pop ds
 pop bp
 pop di
 pop si
 pop dx
 pop cx
 pop bx
 pop ax
.empty:
 ret

ega_x dw 0
%include "houses.inc"
rgb_table: incbin "build/rgbi.bin"
old_table: incbin "build/old.bin"
align 256, db 0
rg_table: incbin "build/rg.bin"
ib_table: incbin "build/ib.bin"
rgb_title: incbin "build/rtitle.bin"
rgb_field: incbin "build/rfield.bin"
rgb_panel: incbin "build/rpanel.bin"
; ORG is 100h, so BH indexes the plane while BL indexes the pixel pair.
align 256, db 0
ega_table: incbin "build/ega.bin"

