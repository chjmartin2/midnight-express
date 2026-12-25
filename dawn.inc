; A four-second sunrise. Keep the final HUD and light the village.
sun_rows dw 0
sunrise:
 mov byte [state],5
 mov bx,1
 call sound
 mov bx,20
 xor di,di
 cmp byte [video],5
 jb .legacy
 mov di,20*160
 mov si,titlepic+20*160
 mov cx,164*80
 rep movsw
 jmp .village
.legacy:
 mov si,sky+20*80
 mov dx,(164<<8)+80
 call copy
.village:
 mov di,3
 mov si,homes+3*HOME_SIZE
 call .lit
 mov di,30
 mov si,homes+4*HOME_SIZE
 call .lit
 mov di,57
 mov si,homes+5*HOME_SIZE
 call .lit
 mov word [sun_rows],0
 call video_full
 call sync
.rise:
 call wait_frame
 inc word [sun_rows]
 cmp byte [video],5
 jb .narrow
 call wide_sun
 jmp .update
.narrow:
 mov ax,[sun_rows]
 mov bx,102
 sub bx,ax
 shl bx,1
 mov bp,ax
 mov si,32
 mul si
 mov si,morning+82*32
 sub si,ax
.row:
 mov di,[rows+bx]
 mov al,[si]
 mov ah,al
 mov cx,12
 rep stosw
 mov cx,16
 rep movsw
 mov cx,12
 rep stosw
 add bx,2
 dec bp
 jnz .row
.update:
 cmp byte [buffered],0
 je .next
 mov ax,[sun_rows]
 cmp ax,82
 je .paint
 test al,7
 jnz .next
.paint:
 mov bx,102
 sub bx,ax
 xor di,di
 mov dh,al
 mov dl,80
 call output_rect
.next:
 cmp word [sun_rows],82
 jae .end
 jmp .rise
.end:
 ret
.lit:
 mov bx,BASE
 mov dx,(44<<8)+HOME_WIDTH
 jmp copy

