; Optional media in separate segments. Both preloaded before enabling play.
music_seg dw 0
fx_seg dw 0
song db 'NIGHT.OPL',0
samples db 'SLEIGH.FX',0
track_pos dw 0
track_due dw 0
track_len dw 0
fx_len dw 0
baseport dw 220h
irq db 7
pic db 0
vector dw 0
oldsb dd 0
active db 0
%include "effects.inc"
pit_song db 'NIGHT.PIT',0
mt_song db 'NIGHT.MT',0
psg_song db 'NIGHT.PSG',0
pit_music db 0
pit_last dw 0
audio_init:
 cmp byte [device],5
 je .speaker
 cmp byte [device],1
 jne .cards
.speaker:
 in al,61h
 and al,3
 mov [gate],al
 call pit_off
 cmp byte [device],5
 jne .pit
 call tandy_off
 mov dx,psg_song
 jmp .read
.pit:
 mov dx,pit_song
 mov ax,[music_seg]
 call read_file
 and ax,0fffeh
 jz .empty
 mov [track_len],ax
 mov byte [pit_music],1
.empty:
 ret
.cards:
 cmp byte [device],4
 jne .fm
 call mt_init
 cmp byte [mt_ready],0
 je .empty
 mov dx,mt_song
 jmp .read
.fm:
 call drum_init
 mov dx,song
.read:
 mov ax,[music_seg]
 call read_file
 mov [track_len],ax
 cmp byte [device],3
 je .bank
 ret
.bank:
 mov dx,samples
 mov ax,[fx_seg]
 call read_file
 cmp ax,16384
 ja .done
 cmp ax,16
 jbe .done
 mov [fx_len],ax
 ; Read A2x0, I5/I7 and D1 from the DOS environment.
 mov es,[2ch]
 xor di,di
.env:
 cmp byte [es:di],0
 je .probe
 push di
 mov si,blaster
 mov cx,8
 repe cmpsb
 je .found
 pop di
 xor al,al
 mov cx,0ffffh
 repne scasb
 jmp .env
.found:
 pop ax
.field:
 mov al,[es:di]
 inc di
 or al,al
 jz .probe
 and al,0dfh
 cmp al,'A'
 jne .i
 cmp byte [es:di],'2'
 jne .done
 mov al,[es:di+1]
 sub al,'0'
 cmp al,8
 ja .done
 mov cl,4
 shl al,cl
 mov [baseport],al
 jmp .field
.i:
 cmp al,'I'
 jne .d
 mov al,[es:di]
 sub al,'0'
 cmp al,5
 je .set
 cmp al,7
 jne .done
.set:
 mov [irq],al
 jmp .field
.d:
 cmp al,'D'
 jne .field
 cmp byte [es:di],'1'
 je .field
.done:
 push ds
 pop es
 ret
.probe:
 call reset_dsp
 jc .done
 cli
 xor ax,ax
 mov es,ax
 mov al,[irq]
 mov cl,al
 add al,8
 shl ax,1
 shl ax,1
 mov di,ax
 mov [vector],di
 mov ax,[es:di]
 mov [oldsb],ax
 mov ax,[es:di+2]
 mov [oldsb+2],ax
 mov word [es:di],sb_irq
 mov [es:di+2],cs
 in al,21h
 mov [pic],al
 mov ah,1
 shl ah,cl
 not ah
 and al,ah
 out 21h,al
 sti
 mov al,0d1h
 call dsp
 mov al,40h
 call dsp
 mov al,131                ; 8000 Hz
 call dsp
 mov byte [active],1
 jmp .done
blaster db 'BLASTER='
read_file:
 push ds
 push ax
 mov ax,3d00h
 int 21h
 pop ds
 jc .err
 mov bx,ax
 xor dx,dx
 mov cx,65535
 mov ah,3fh
 int 21h
 jnc .close
 xor ax,ax
.close:
 push ax
 mov ah,3eh
 int 21h
 pop ax
 pop ds
 ret
.err:
 xor ax,ax
 pop ds
 ret
reset_dsp:
 mov dx,[baseport]
 add dx,6
 mov al,1
 out dx,al
 mov cx,16
.spin:
 in al,dx
 loop .spin
 xor al,al
 out dx,al
 add dx,8
 mov cx,4096
.poll:
 in al,dx
 test al,80h
 jnz .read
 loop .poll
 stc
 ret
.read:
 sub dx,4
 in al,dx
 cmp al,0aah
 je .good
 stc
 ret
.good:
 clc
 ret
dsp:
 push ax
 push cx
 push dx
 mov ah,al
 mov dx,[baseport]
 add dx,0ch
 mov cx,2048
.busy:
 in al,dx
 test al,80h
 jz .write
 loop .busy
 jmp .out
.write:
 mov al,ah
 out dx,al
.out:
 pop dx
 pop cx
 pop ax
 ret
%ifdef SOUNDTEST
completed db 0
%endif
sb_irq:
%ifdef SOUNDTEST
 inc byte [cs:completed]
%endif
 push ax
 push dx
 mov dx,[cs:baseport]
 add dx,0eh
 in al,dx
 mov al,20h
 out 20h,al
 pop dx
 pop ax
 iret
sound:
 cmp byte [device],3
 je .sb
 jmp short_fx
.sb:
 cmp byte [active],0
 je .ret
 push ax
 push bx
 push cx
 push dx
 push es
 mov es,[fx_seg]
 shl bx,1
 shl bx,1
 mov cx,[es:bx+2]
 mov dx,[es:bx]
 mov ax,dx
 add ax,cx
 jc .out
 cmp ax,[fx_len]
 jae .out
 ; Stop a previous single-cycle transfer before arming DMA1.
 mov al,0d0h
 call dsp
 pushf
 cli
 mov al,5
 out 0ah,al
 xor al,al
 out 0ch,al
 mov al,49h
 out 0bh,al
 mov ax,dx
 out 2,al
 mov al,ah
 out 2,al
 mov ax,[fx_seg]
 mov al,ah
 mov ah,cl
 mov cl,4
 shr al,cl
 mov cl,ah
 out 83h,al
 mov ax,cx
 out 3,al
 mov al,ah
 out 3,al
 mov al,1
 out 0ah,al
 popf
 mov al,14h
 call dsp
 mov al,cl
 call dsp
 mov al,ch
 call dsp
.out:
 pop es
 pop dx
 pop cx
 pop bx
 pop ax
.ret:
 ret
; OPL2 register AL, data AH. Delays are ISA reads, independent of CPU speed.
opl:
 mov dx,388h
 out dx,al
 %rep 6
 in al,dx
 %endrep
 inc dx
 mov al,ah
 out dx,al
 dec dx
 %rep 35
 in al,dx
 %endrep
 ret
; The single note lane is already time-indexed. Use the existing BIOS
; clock hook, never a high-frequency mixer. The foreground owns FX.
pit_tick:
 push bx
 mov bx,[cs:track_pos]
 add bx,2
 cmp bx,[cs:track_len]
 jb .ok
 xor bx,bx
.ok:
 mov [cs:track_pos],bx
 cmp word [cs:pit_ptr],0
 jne .exit
 push ax
 push ds
 mov ds,[cs:music_seg]
 mov ax,[bx]
 pop ds
 cmp ax,[cs:pit_last]
 je .restore
 mov [cs:pit_last],ax
 or ax,ax
 jz .mute
 push ax
 mov al,0b6h
 out 43h,al
 pop ax
 out 42h,al
 mov al,ah
 out 42h,al
 in al,61h
 or al,3
 jmp .write
.mute:
 in al,61h
 and al,0fch
.write:
 out 61h,al
.restore:
 pop ax
.exit:
 pop bx
 ret

tandy_off:
 mov al,9fh
 out 0c0h,al
 mov al,0bfh
 out 0c0h,al
 mov al,0dfh
 out 0c0h,al
 mov al,0ffh
 out 0c0h,al
 ret
music:
 cmp byte [device],1
 je .ret
 cmp word [track_len],0
 je .ret
 mov ax,[ticks]
 sub ax,[track_due]
 jns .due
.ret:
 ret
.due:
 push ds
 push si
 mov ds,[music_seg]
 mov si,[cs:track_pos]
 mov bx,[cs:track_len]
 sub bx,si
 cmp bx,2
 jb .bad
 lodsb
 or al,al
 jz .bad
 xor ah,ah
 add [cs:track_due],ax
 lodsb
 mov cl,al
 xor ch,ch
 sub bx,2
 jcxz .advance
 cmp cx,bx
 ja .bad
 cmp byte [cs:device],5
 je .tandy
 cmp byte [cs:device],4
 je .uart
 shr bx,1
 cmp cx,bx
 ja .bad
.reg:
 lodsw
 call opl
 loop .reg
 jmp .advance
.tandy:
 lodsb
 out 0c0h,al
 loop .tandy
 jmp .advance
.uart:
 push cs
 pop ds
.send:
 push ds
 mov ds,[music_seg]
 lodsb
 pop ds
 push cx
 call mt_send
 pop cx
 cmp byte [mt_ready],0
 je .bad
 loop .send
.advance:
 cmp si,[cs:track_len]
 jb .save
 xor si,si
.save:
 mov [cs:track_pos],si
 pop si
 pop ds
 ret
.bad:
 mov word [cs:track_len],0
 pop si
 pop ds
 ret

audio_stop:
 call effects_stop
 cmp byte [active],0
 je .fm
 mov al,0d0h
 call dsp
 mov al,0d3h
 call dsp
 mov al,5
 out 0ah,al
 call reset_dsp
 cli
 mov al,[pic]
 out 21h,al
 xor ax,ax
 mov es,ax
 mov di,[vector]
 mov ax,[oldsb]
 mov [es:di],ax
 mov ax,[oldsb+2]
 mov [es:di+2],ax
 sti
.fm:
 cmp byte [device],2
 jb .ret
 cmp byte [device],3
 ja .ret
 cmp word [track_len],0
 je .ret
 mov al,0b0h
 xor ah,ah
.off:
 push ax
 call opl
 pop ax
 inc al
 cmp al,0b9h
 jne .off
.ret:
 ret


