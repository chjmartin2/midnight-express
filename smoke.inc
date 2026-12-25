; Included only in the Staging integration test.
capture_name db 'CHECK.BIN',0
capture_handle dw 0
smoke_start:
 mov dx,capture_name
 xor cx,cx
 mov ah,3ch
 int 21h
 mov [capture_handle],ax
 call snapshot
 ret
smoke_run:
%ifdef MODE_REPLAY
%ifdef RATE
 mov ax,[ticks]
 mov [rate_start],ax
%endif
 ; Run the same controls through each renderer, saving each hardware page.
.step:
%ifndef RATE
 call snapshot
 mov bx,[capture_handle]
 mov dx,replay_fx
 mov cx,2
 mov ah,40h
 int 21h
 mov word [replay_fx],-1
%endif
 mov bx,[frame]
 cmp bx,replay_end-replay_keys
 jae .done
 mov al,[replay_keys+bx]
 mov ah,al
 and ah,1
 mov [keys+48h],ah
 and al,2
 mov [keys+50h],al
 test byte [replay_keys+bx],4
 jz .move
 mov byte [fire],1
.move:
 call erase
 call logic
 call render
 jmp .step
.done:
%ifdef RATE
 mov ax,[ticks]
 sub ax,[rate_start]
 mov [rate_start],ax
 mov bx,[capture_handle]
 mov dx,rate_start
 mov cx,2
 mov ah,40h
 int 21h
%endif
 mov ah,3eh
 int 21h
 jmp quit
rate_start dw 0
replay_fx dw -1
replay_keys: incbin "build/moves.bin"
replay_end:
%else
 call snapshot
 mov byte [fire],1
.loop:
 call erase
 call logic
 call render
 cmp word [frame],12
 jb .loop
 call snapshot
 mov word [house],4
 mov word [house+6],42
 mov word [house+12],80
 mov byte [skipped],1
 mov word [house+4],1
 mov word [house+10],1
 mov word [house+16],1
 mov word [passed],TOTAL
 mov word [hits],TOTAL
 call render
 mov si,p3
 call panel
 call snapshot
 cmp byte [video],5
 jb .effects
 mov si,p4
 call panel
 call snapshot
 call init_sky
 call render
 call video_full
 call snapshot
 call sunrise
 call snapshot
.effects:
 xor bx,bx
.fx:
 push bx
 call sound
 mov di,[ticks]
.wait:
 call service
 hlt
 mov ax,[ticks]
 sub ax,di
 cmp ax,30
 jb .wait
 pop bx
 inc bx
 cmp bx,4
 jb .fx
 ; Record the live cursor for a second check after the four FX.
 mov ax,[track_len]
 mov [capture_name+4],ax
 mov ax,[track_pos]
 mov [capture_name+6],ax
 mov al,[video]
 cmp byte [no_snow],0
 je .id
 mov al,7
.id:
 mov ah,[device]
 mov [capture_name],ax
 mov al,[active]
 mov ah,[mt_ready]
 mov [capture_name+2],ax
 mov bx,[capture_handle]
 mov dx,capture_name
 mov cx,8
 mov ah,40h
 int 21h
 mov ah,3eh
 int 21h
 jmp quit
%endif
snapshot:
 mov bx,[capture_handle]
 mov ax,[screen]
 mov cx,16384
 cmp byte [video],5
 jb .save
 mov cx,32000
.save:
 call .write
 cmp byte [video],5
 je .planes
 mov ax,[adapter_seg]
 mov cx,16384
 cmp byte [video],6
 jne .write
 mov cx,32768
.write:
 push ds
 mov ds,ax
 xor dx,dx
 mov ah,40h
 int 21h
 pop ds
 ret
.planes:
 mov ax,4
.plane:
 push ax
 mov dx,3ceh
 out dx,ax
 mov ax,0a000h
 mov cx,8000
 call .write
 pop ax
 inc ah
 cmp ah,4
 jb .plane
 ret
