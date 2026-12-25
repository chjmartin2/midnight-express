; Midnight Express - DOS 2+, IBM PC/XT, CGA NTSC
cpu 8086
bits 16
org 100h
%define CLOCK 19886
%define HSTEP 38
%define TOTAL 1000
%define RAMP 2400
%define BASE_DRAIN 2600
%define KNEE 2700
%define BASE 140
%define HOME_WIDTH 21
%define HOME_SIZE (HOME_WIDTH*44)
jmp start
db 'MIDNIGHT-XT',0
; Debug directory used by the headless observer. No test code in the loop.
dw ticks,frame,px,py,energy,magic,points,hits,house,canex,cy,boxes,keys,state
dw tick_start,tick_end,enter_title,finish,track_pos,passed,best,scroll_frac,drain,fuel_frac,points_hi,best_hi,fire,main,dawn_done
ticks dw 0
phase dw 0
next dw 0
old8 dd 0
old9 dd 0
keys times 128 db 0
fire db 0
pausekey db 0
state db 0
best dw 0                 ; session record survives restart
best_hi dw 0
shown_energy dw -1
shown_magic dw -1
shown_hits dw -1
shown_points dw -1
shown_time dw -1
shown_house dw -1
; 3 houses (x center, ordinal, delivered flag), 3 gifts (x, y, age, live)
initial:
frame dw 0
px dw 10
py dw 63
energy dw 32
magic dw 32
points dw 0
points_hi dw 0
hits dw 0
house dw 45,1,0, 83,2,0, 121,3,0
canex dw 63
cy dw 48
boxes times 12 dw 0
delay dw 0
drain dw 0                ; Q14 fraction of one unit
fuel_frac dw 0
velocity dw RAMP
speed dw 1
scroll_frac dw 0
passed dw 0
streak dw 0
candyindex dw 0
initial_len equ $-initial
saved times initial_len db 0
heights dw 91,30,74,46,105,59,24,84,41,98,63,34,102,52,29,77
rows:
%assign j 0
%rep 200
dw (j&1)*8192+(j/2)*80
%assign j j+1
%endrep

start:
 cld
 mov ax,cs
 add ax,1000h
 mov [music_seg],ax
 add ax,1000h
 ; Round DMA storage up to a physical 64 KiB boundary.
 add ax,0fffh
 and ax,0f000h
 mov [fx_seg],ax
 add ax,1000h
 cmp ax,[2]
 jbe .memory
 mov dx,nomem
 mov ah,9
 int 21h
 ret
.memory:
 mov si,initial
 mov di,saved
 mov cx,initial_len
 rep movsb
 call setup
 call joy_init
 call audio_init
 cmp byte [video],5
 jb .ordinary
 call wide_load
.ordinary:
 call video_init
 cli
 xor ax,ax
 push es
 mov es,ax
 mov ax,[es:32]
 mov [old8],ax
 mov ax,[es:34]
 mov [old8+2],ax
 mov ax,[es:36]
 mov [old9],ax
 mov ax,[es:38]
 mov [old9+2],ax
 mov word [es:32],irq0
 mov [es:34],cs
 mov word [es:36],irq1
 mov [es:38],cs
 pop es
 mov al,36h
 out 43h,al
 mov ax,CLOCK
 out 40h,al
 mov al,ah
 out 40h,al
 sti
enter_title:
 call wait_enter
 call cache_init
restart:
 push es
 push ds
 pop es
 mov si,saved
 mov di,initial
 mov cx,initial_len
 rep movsb
 pop es
 mov byte [state],1
 mov byte [fire],0
 mov byte [pausekey],0
 call init_sky
 call render
 call video_full
 call sync
main:
 call wait_frame
 call joy_axes
 cmp byte [pausekey],0
 je tick_start
 mov byte [pausekey],0
 mov si,p4
 call panel
 mov byte [state],2
.paused:
 call idle
 cmp byte [pausekey],0
 je .paused
 mov byte [pausekey],0
 mov byte [fire],0
 mov byte [state],1
 call init_sky
 call render
 call video_full
 call sync
 jmp main
tick_start:
 call erase
.step:
 call logic
 cmp byte [buffered],0
 je .draw
 cmp word [energy],0
 je .draw
 cmp word [magic],0
 je .draw
 cmp word [passed],TOTAL
 jae .draw
 mov ax,[ticks]
 sub ax,[next]
 js .draw
 ; Catch up to the PIT before painting a slower planar display.
 add word [next],3
 mov byte [skipped],1
 call service
 jmp .step
.draw:
 call render
tick_end:
 cmp word [energy],0
 je .hungry
 cmp word [magic],0
 je .forgotten
 cmp word [passed],TOTAL
 jb main
 call sunrise
 mov si,p2
 cmp word [hits],TOTAL
 jne finish
 mov si,p3
 jmp finish
.hungry:
 mov si,p0
 jmp crash
.forgotten:
 mov si,p1
crash:
 push si
 mov bx,3
 call sound
 mov byte [state],3
.fall:
 call wait_frame
 call erase
 add word [py],5
 call render
 mov di,[px]
 mov bx,[py]
 mov dx,1612h
 mov si,s1
 call masked
 mov di,[px]
 mov bx,[py]
 mov dx,1612h
 call output_rect
 cmp word [py],161
 jb .fall
 pop si
finish:
 mov ax,[points]
 mov dx,[points_hi]
 cmp dx,[best_hi]
 jb .panel
 ja .record
 cmp ax,[best]
 jbe .panel
.record:
 mov [best],ax
 mov [best_hi],dx
 push si
 call show_best
 pop si
.panel:
 mov byte [state],4
 call panel
dawn_done:
 call wait_enter
 jmp restart

panel:
 push si
 mov bx,190
 xor di,di
 mov dx,0a50h
 call output_rect
 pop si
 mov bx,78
 mov di,8
 mov dx,2c40h
 call copy
 mov word [rgb_source],rgb_panel-78
 mov bx,78
 mov di,8
 mov dx,2c40h
 call output_rect
 mov word [rgb_source],rgb_field
 ret
wait_enter:
 mov byte [joy_edge],0
.press:
 call idle
 cmp byte [joy_edge],0
 jne .started
 cmp byte [keys+1ch],0
 je .press
.release:
 call idle
 cmp byte [keys+1ch],0
 jne .release
.started:
 ret
sync:
 mov ax,[ticks]
 add ax,3
 mov [next],ax
 ret
wait_frame:
 call service
 mov ax,[ticks]
 sub ax,[next]
 jns .ready
 hlt
 jmp wait_frame
.ready:
 cmp byte [buffered],0
 jne .normal
 cmp ax,6
 ja sync
.normal:
 add word [next],3
 ret
idle:
 hlt
service:
 cmp byte [keys+1],0
 jne quit
 call joy_buttons
 call effects_tick
 jmp music
quit:
 cli
 xor ax,ax
 mov es,ax
 mov ax,[old8]
 mov [es:32],ax
 mov ax,[old8+2]
 mov [es:34],ax
 mov ax,[old9]
 mov [es:36],ax
 mov ax,[old9+2]
 mov [es:38],ax
 mov al,36h
 out 43h,al
 xor al,al
 out 40h,al
 out 40h,al
 sti
 call audio_stop
 call video_stop
 mov ax,4c00h
 int 21h
irq0:
 inc word [cs:ticks]
 cmp byte [cs:pit_music],0
 je .clock
 call pit_tick
.clock:
 add word [cs:phase],CLOCK
 jc .bios
 push ax
 mov al,20h
 out 20h,al
 pop ax
 iret
.bios:
 jmp far [cs:old8]
irq1:
 push ax
 push bx
 in al,60h
 mov bl,al
 in al,61h
 mov ah,al
 or al,80h
 out 61h,al
 mov al,ah
 out 61h,al
 cmp bl,0e0h
 je .ack
 xor bh,bh
 mov al,bl
 and bl,7fh
 test al,80h
 jnz .up
 cmp byte [cs:keys+bx],0
 jne .ack
 mov byte [cs:keys+bx],1
 cmp bl,24h
 je .controller
 cmp bl,25h
 jne .space
.controller:
 mov [cs:joy_cmd],bl
 jmp .ack
.space:
 cmp bl,39h
 jne .p
 mov byte [cs:fire],1
.p:
 cmp bl,19h
 jne .ack
 mov byte [cs:pausekey],1
 jmp .ack
.up:
 mov byte [cs:keys+bx],0
.ack:
 mov al,20h
 out 20h,al
 pop bx
 pop ax
 iret

logic:
 inc word [frame]
 cmp byte [joy_y],-1
 je .go_up
 cmp byte [keys+48h],0
 je .down
.go_up:
 cmp word [py],25
 jb .down
 sub word [py],3
.down:
 cmp byte [joy_y],1
 je .go_down
 cmp byte [keys+50h],0
 je .left
.go_down:
 cmp word [py],113
 ja .left
 add word [py],3
.left:
 cmp byte [joy_x],-1
 je .go_left
 cmp byte [keys+4bh],0
 je .right
.go_left:
 cmp word [px],1
 jbe .right
 dec word [px]
.right:
 cmp byte [joy_x],1
 je .go_right
 cmp byte [keys+4dh],0
 je .move
.go_right:
 cmp word [px],61
 jae .move
 inc word [px]
.move:
 ; 1x to 2.5x over 180 seconds, then a gentler rise towards 3x.
 mov ax,[frame]
 cmp ax,3600
 jbe .rate
 sub ax,3600
 mov cl,4
 shr ax,cl
 add ax,3600
.rate:
 add ax,RAMP
 mov [velocity],ax
 add ax,[scroll_frac]
 xor dx,dx
 mov bx,RAMP
 div bx
 mov [scroll_frac],dx
 mov [speed],ax
 mov bx,house
.next:
 mov ax,[speed]
 sub [bx],ax
 cmp word [bx],9-HOME_WIDTH
 jg .keep
 inc word [passed]
 cmp word [bx+4],0
 jne .recycle
 mov word [streak],0
.recycle:
 add word [bx],3*HSTEP
 add word [bx+2],3
 mov word [bx+4],0
.keep:
 add bx,6
 cmp bx,canex
 jb .next
 mov ax,[speed]
 sub [canex],ax
 cmp word [canex],0
 jl .spawn
 mov ax,[canex]
 sub ax,[px]
 cmp ax,-4
 jl .drain
 cmp ax,17
 jg .drain
 mov ax,[cy]
 sub ax,[py]
 cmp ax,-14
 jl .drain
 cmp ax,20
 jg .drain
 add word [energy],22
 cmp word [energy],32
 jbe .fed
 mov word [energy],32
.fed:
 add word [points],25
 adc word [points_hi],0
 mov bx,2
 call sound
.spawn:
 mov word [canex],92
 mov bx,[candyindex]
 mov ax,[heights+bx]
 mov [cy],ax
 add bx,2
 and bx,31
 mov [candyindex],bx
.drain:
 ; Early and middle curve in Q14 units per frame. Once both caps bind,
 ; skip the polynomial to avoid overflow on long runs.
 mov ax,[frame]
 mov cx,0ffffh
 cmp ax,4000
 ja .limits
 mov cx,ax
 shr cx,1
 add cx,BASE_DRAIN
 mul ax
 mov bx,4096
 div bx
 add cx,ax
 mov ax,[frame]
 sub ax,KNEE
 jbe .limits
 mul ax
 mov bx,192
 div bx
 add cx,ax
.limits:
 ; Limit consumption per distance, even on a perfect late-game run.
 ; Fuel <= 3600/16384 per byte, magic <= 6000/16384 per byte.
 mov dx,[velocity]
 mov ax,dx
 shr ax,1
 add ax,dx
 mov bx,ax
 add bx,dx
 cmp ax,cx
 jbe .fuel
 mov ax,cx
.fuel:
 cmp bx,cx
 jbe .apply
 mov bx,cx
.apply:
 mov cl,14
 add ax,[fuel_frac]
 mov [fuel_frac],ax
 and word [fuel_frac],3fffh
 shr ax,cl
 sub [energy],ax
 ja .magic
 mov word [energy],0
 ret
.magic:
 add bx,[drain]
 mov [drain],bx
 and word [drain],3fffh
 shr bx,cl
 sub [magic],bx
 ja .flight
 mov word [magic],0
 ret
.flight:
 mov si,boxes
.nextgift:
 cmp word [si+6],0
 je .advance
 inc word [si+4]
 mov ax,[si+4]
 test al,1
 jz .vertical
 inc word [si]
.vertical:
 shr ax,1
 shr ax,1
 add ax,4
 add [si+2],ax
 cmp word [si],76
 ja .miss
 cmp word [si+2],138
 jb .advance
 mov bx,house
.check:
 cmp word [bx+2],TOTAL
 ja .more
 cmp word [bx+4],0
 jne .more
 mov ax,[si]
 add ax,2+5
 sub ax,[bx]
 cmp ax,10
 jbe .hit
.more:
 add bx,6
 cmp bx,canex
 jb .check
.miss:
 mov word [streak],0
 cmp word [magic],3
 jbe .zero
 sub word [magic],3
 jmp .landed
.zero:
 mov word [magic],0
 mov word [si+6],0
 ret
.hit:
 mov word [bx+4],1
 inc word [hits]
 cmp word [streak],5
 jae .award
 inc word [streak]
.award:
 mov ax,[streak]
 mov dx,20
 mul dx
 add ax,80
 add [points],ax
 adc word [points_hi],0
 add word [magic],15
 cmp word [magic],32
 jbe .ding
 mov word [magic],32
.ding:
 mov bx,1
 call sound
.landed:
 mov word [si+6],0
.advance:
 add si,8
 cmp si,delay
 jb .nextgift
 cmp word [delay],0
 je .fire
 dec word [delay]
.fire:
 xor al,al
 xchg al,[fire]
 or al,al
 jz .end
 cmp word [delay],0
 jne .end
 mov si,boxes
.slot:
 cmp word [si+6],0
 je .launch
 add si,8
 cmp si,delay
 jb .slot
 ret
.launch:
 mov ax,[px]
 add ax,4
 mov [si],ax
 mov ax,[py]
 add ax,17
 mov [si+2],ax
 mov word [si+4],0
 mov word [si+6],1
 mov word [delay],6
 xor bx,bx
 call sound
.end:
 ret

; Render only moving rectangles. Source graphics are linear RAM rows.
; Screen rows alternate between banks, then advance by 80 bytes.
full:
 xor bx,bx
 xor di,di
 mov dx,0c850h
copy:
 cmp byte [cs:video],5
 jb .legacy
 xor al,al
 jmp wide_art_copy
.legacy:
 xor ax,ax
 mov al,dl
 mov bp,ax
 xor cx,cx
 shl bx,1
 add di,[ss:rows+bx]
.row:
 mov cx,bp
 rep movsb
 sub di,bp
 xor di,2000h
 test di,2000h
 jnz .odd
 add di,80
.odd:
 dec dh
 jnz .row
 ret
restore:
 cmp byte [video],5
 jb .legacy
 jmp wide_restore
.legacy:
 ; Limit restored rows to the snow line during a crash.
 mov ax,bx
 add al,dh
 cmp al,184
 jbe .height
 mov dh,184
 sub dh,bl
 jbe .done
.height:
 mov ax,80
 mul bl
 add ax,di
 add ax,sky
 mov si,ax
 mov al,80
 sub al,dl
 jmp strided
.done:
 ret
; al = bytes to skip between source rows
strided:
 cmp byte [video],5
 jb .legacy
 jmp wide_art_copy
.legacy:
 xor ah,ah
 mov bp,ax
 shl bx,1
 add di,[rows+bx]
 xor cx,cx
 xor bx,bx
 mov bl,dl
.line:
 ; MOVSW also saves instruction overhead on an 8-bit bus. REP
 ; preserves the low-bit carry for the final odd byte.
 mov cx,bx
 shr cx,1
 rep movsw
 jnc .even
 movsb
.even:
 add si,bp
 sub di,bx
 xor di,2000h
 test di,2000h
 jnz .odd
 add di,80
.odd:
 dec dh
 jnz .line
 ret
masked:
 cmp byte [video],5
 jb .legacy
 jmp wide_masked
.legacy:
 shl bx,1
 add di,[rows+bx]
 mov al,dh
 mul dl
 mov bp,si
 add bp,ax
 xor bx,bx
 mov bl,dl
 xor cx,cx
.line:
 mov cx,bx
.pixel:
 cmp cx,1
 je .byte
 mov ax,[es:di]
 and ax,[bp]
 or ax,[si]
 stosw
 add si,2
 add bp,2
 sub cx,2
 jnz .pixel
 jmp .nextrow
.byte:
 mov al,[es:di]
 and al,[bp]
 or al,[si]
 stosb
 inc si
 inc bp
.nextrow:
 sub di,bx
 xor di,2000h
 test di,2000h
 jnz .odd
 add di,80
.odd:
 dec dh
 jnz .line
 ret

%include "shadow.inc"
erase:
 mov ax,[frame]
 mov [old_frame],ax
 push es
 mov es,[shadow]
 mov bp,oldobjects
 mov di,[px]
 mov bx,[py]
 mov dx,1612h
 call remember
 mov di,[canex]
 cmp di,75
 ja .gifts
 mov bx,[cy]
 mov dx,1005h
 call remember
.gifts:
 mov si,boxes
.each:
 cmp word [si+6],0
 je .skip
 push si
 mov di,[si]
 mov bx,[si+2]
 mov dx,0a04h
 call remember
 pop si
.skip:
 add si,8
 cmp si,delay
 jb .each
 mov [oldend],bp
 pop es
 ret

render:
 push es
 mov es,[shadow]
 mov di,[canex]
 cmp di,75
 ja .gifts
 mov bx,[cy]
 mov dx,1005h
 mov si,cane
 call masked
.gifts:
 mov si,boxes
.each:
 cmp word [si+6],0
 je .skip
 push si
 mov di,[si]
 mov bx,[si+2]
 mov dx,0a04h
 mov si,gift
 call masked
 pop si
.skip:
 add si,8
 cmp si,delay
 jb .each
 mov di,[px]
 mov bx,[py]
 mov dx,1612h
 mov si,s0
 test word [frame],4
 jz .legs
 mov si,s1
.legs:
 call masked
 pop es
 cmp byte [skipped],0
 je .houses
 cmp byte [video],5
 jb .narrow
 xor ax,ax
 mov di,140*160
 mov cx,44*80
 rep stosw
 jmp .houses
.narrow:
 xor ax,ax
 mov di,70*80
 mov cx,22*40
 rep stosw
 mov di,70*80+8192
 mov cx,22*40
 rep stosw
.houses:
 mov byte [rgb_batch],1
 call flush
 mov si,house
.house:
 push si
 call draw_home
 pop si
 add si,6
 cmp si,canex
 jb .house
.hud:
 ; Compare game values instead of reading the display. Each changed
 ; field redraws its own digits or bar, including any cleared pixels.
 mov ax,[energy]
 cmp ax,[shown_energy]
 je .magic
 mov [shown_energy],ax
 mov di,2
 mov dl,0bbh
 call gauge
 mov di,2
 call .bar
.magic:
 mov ax,[magic]
 cmp ax,[shown_magic]
 je .gifts_count
 mov [shown_magic],ax
 mov di,23
 mov dl,0eeh
 call gauge
 mov di,23
 call .bar
.gifts_count:
 mov ax,[hits]
 cmp ax,[shown_hits]
 je .score
 mov [shown_hits],ax
 mov di,49
 mov cx,4
 call number
 mov di,43
 mov dx,0708h
 call .top
.score:
 ; No step can award 65536 points between redraws.
 mov ax,[points]
 cmp ax,[shown_points]
 je .passed
 mov [shown_points],ax
 mov dx,[points_hi]
 mov di,70
 mov bx,9
 call score_num
 mov di,60
 mov dx,070ch
 call .top
.passed:
 mov ax,[passed]
 cmp ax,[shown_house]
 je .clock
 mov [shown_house],ax
 mov di,65
 mov cx,4
 mov bx,191
 call print_num
 mov di,59
 mov dx,0a08h
 mov bx,190
 call output_rect
.clock:
 mov ax,[frame]
 xor dx,dx
 mov bx,20
 div bx
 cmp ax,[shown_time]
 je .done
 mov [shown_time],ax
 xor dx,dx
 mov bx,60
 div bx
 push dx
 mov di,14
 mov cx,2
 mov bx,191
 call print_num
 pop ax
 mov di,20
 mov cx,2
 mov bx,191
 call print_num
 mov di,12
 mov dx,0a0ah
 mov bx,190
 call output_rect
.done:
 call video_frame
 mov byte [skipped],0
 mov byte [rgb_batch],0
 cmp byte [no_snow],0
 je .exit
 call rgb_drain
.exit:
 ret
.bar:
 mov bx,10
 mov dx,0610h
 jmp .map
.top:
 mov bx,9
.map:
 cmp byte [video],3
 jne .send
 ; Text rows 6..10 map to the five source lines 10..14.
 mov bx,12
 mov dh,10
.send:
 jmp output_rect

show_best:
 mov ax,[best]
 mov dx,[best_hi]
 mov di,43
 mov bx,191
score_num:
 ; Six digits, split into two and four to keep DIV safe on the 8088.
 mov cx,10000
 div cx
 push ax
 push bx
 mov ax,dx
 mov cx,4
 call print_num
 pop bx
 pop ax
 mov cx,2
 jmp print_num

draw_home:
 cmp word [si+2],TOTAL
 ja .end
 mov di,[si]
 sub di,9
 cmp di,80
 jge .end
 mov ax,si
 sub ax,house
 
 ; Three house variants in consecutive rows of the asset bank.
 or ax,ax
 jz .index
 cmp ax,6
 mov ax,HOME_SIZE
 je .index
 add ax,HOME_SIZE
.index:
 cmp word [si+4],0
 je .unlit
 add ax,3*HOME_SIZE
.unlit:
 add ax,homes
 mov si,ax
 mov dx,(44<<8)+HOME_WIDTH
 test di,di
 jns .right
 add dx,di
 sub si,di
 xor di,di
 jmp .clip
.right:
 cmp di,80-HOME_WIDTH
 jbe .clip
 mov ax,80
 sub ax,di
 mov dl,al
.clip:
 mov al,HOME_WIDTH
 sub al,dl
 mov bx,BASE
 cmp byte [video],3
 jne .normal
 cmp byte [skipped],0
 jne .normal
 push di
 push dx
 call strided
 pop dx
 pop di
 mov bx,BASE
 jmp output_rect
.normal:
 jmp strided
.end:
 ret

gauge:
 cmp byte [video],5
 jb .legacy
 jmp wide_gauge
.legacy:
 cmp ax,8
 ja .draw
 mov dl,0cch
.draw:
 mov bx,[palette]
 or bx,bx
 jz .mapped
 push ax
 mov al,dl
 xlatb
 mov dl,al
 pop ax
.mapped:
 mov bx,ax
 and bx,1
 shr ax,1
 mov bp,ax
 mov dh,6
 add di,[rows+10*2]
.row:
 mov cx,bp
 mov al,dl
 rep stosb
 mov cx,16
 sub cx,bp
 test bx,bx
 jz .clear
 and al,0f0h
 stosb
 dec cx
.clear:
 xor al,al
 rep stosb
 sub di,16
 xor di,2000h
 test di,2000h
 jnz .odd
 add di,80
.odd:
 dec dh
 jnz .row
 ret
number:
 mov bx,9
print_num:
 push bx
 push cx
 push di
 xor dx,dx
 mov bx,10
 div bx
 push ax
 mov ax,14
 mul dx
 mov si,digits
 add si,ax
 mov dx,0702h
 mov bp,sp
 mov bx,[bp+6]
 call copy
 pop ax
 pop di
 pop cx
 pop bx
 sub di,2
 loop print_num
 ret
%include "dawn.inc"
%include "joystick.inc"
%include "audio.inc"
nomem db 'Midnight Express needs 256K of free DOS memory.',13,10,'$'
skipped db 0
%include "setup.inc"
%include "wide.inc"
%include "video.inc"
align 16, db 0
titlepic: incbin "build/title.rle"
sky: incbin "build/sky.bin"
s0: incbin "build/s0.bin"
s1: incbin "build/s1.bin"
gift: incbin "build/gift.bin"
cane: incbin "build/cane.bin"
digits: incbin "build/digits.bin"
homes:
%assign n 0
%rep 6
incbin %strcat("build/h",%str(n),".bin")
%assign n n+1
%endrep
p0: incbin "build/p0.bin"
p1: incbin "build/p1.bin"
p2: incbin "build/p2.bin"
p3: incbin "build/p3.bin"
morning: incbin "build/sun.bin"
p4: incbin "build/p4.bin"
art_end:
