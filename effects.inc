; Nonmusical effects. BX = launch, delivery, cane or crash.
device db 3
gate db 0
pit_bank: incbin "build/pit.bin"
pit_ptr dw 0
last_word dw 0
fx_start dw 0
mt_ready db 0
; The score uses 35,38,42,49,51,56,68,70. Reserve disjoint factory
; rhythm keys so a music note-off cannot swallow a gameplay cue.
; Each record holds two (key, velocity) pairs on MIDI channel 10.
mt_layers:
 db 37,127,62,121          ; launch: rim and muted conga
 db 39,127,54,127          ; delivery: clap and tambourine
 db 71,112,75,118          ; cane: short whistle and claves
 db 43,127,40,127          ; crash: low tom and electric snare
mt_hold db 4,12,8,22
mt_left times 4 db 0
mt_time dw 0
mt_any db 0
drums db 02h,04h,08h,10h
short_fx:
 push ax
 push bx
 push cx
 push dx
 push si
 mov ax,[ticks]
 mov [fx_start],ax
 cmp byte [device],5
 je .speaker
 cmp byte [device],1
 jne .card
.speaker:
 mov cl,6
 shl bx,cl
 add bx,pit_bank
 mov [pit_ptr],bx
 mov word [last_word],0ffffh
 call effects_tick
 jmp .done
.card:
 cmp byte [device],4
 je .mt
 mov ax,20bdh
 call opl
 mov ah,[drums+bx]
 or ah,20h
 mov al,0bdh
 call opl
 jmp .done
.mt:
 cmp byte [mt_ready],0
 je .done
 call mt_tick
 cmp byte [mt_left+bx],0
 je .attack
 call mt_release
.attack:
 mov al,[mt_hold+bx]
 mov [mt_left+bx],al
 mov byte [mt_any],1
 mov al,99h
 call mt_pair
.done:
 pop si
 pop dx
 pop cx
 pop bx
 pop ax
 ret
effects_tick:
 cmp word [pit_ptr],0
 jne .pit
 cmp byte [mt_any],0
 je .ret
 jmp mt_tick
.pit:
 mov bx,[ticks]
 sub bx,[fx_start]
 cmp bx,32
 jae .end
 shl bx,1
 add bx,[pit_ptr]
 mov ax,[bx]
 cmp ax,-1
 je .end
 cmp ax,[last_word]
 je .ret
 mov [last_word],ax
 or ax,ax
 jz pit_off
 push ax
 mov al,0b6h
 out 43h,al
 pop ax
 out 42h,al
 mov al,ah
 out 42h,al
 in al,61h
 or al,3
 out 61h,al
.ret:
 ret
.end:
 call pit_off
 mov word [pit_last],0
 mov word [pit_ptr],0
 ret
pit_off:
 in al,61h
 and al,0fch
 out 61h,al
 ret

; OPL2 rhythm voices 6..8. Percussive envelopes release in hardware.
drum_regs:
 dw 20bdh,00b6h,00b7h,00b8h
 dw 0130h,0133h,0131h,0134h,0132h,0135h
 dw 1050h,0853h,0c51h,0c54h,1052h,0a55h
 dw 0fa70h,0f871h,0f872h,0f873h,0f974h,0f675h
 dw 0f990h,0f991h,0f992h,0f993h,0f994h,0f995h
 dw 04c6h,08a6h,09b6h,034a7h,0db7h,0b0a8h,09b8h
drum_count equ ($-drum_regs)/2
drum_init:
 mov si,drum_regs
 mov cx,drum_count
.next:
 lodsw
 call opl
 loop .next
 ret

; UART-compatible MPU-401. Bound every status poll for missing hardware.
mt_init:
 mov dx,331h
 mov cx,8192
.wait:
 in al,dx
 test al,40h
 jz .uart
 loop .wait
 ret
.uart:
 mov al,3fh
 out dx,al
 mov cx,8192
.ack:
 in al,dx
 test al,80h
 jnz .next
 dec dx
 in al,dx
 inc dx
 cmp al,0feh
 je .ready
.next:
 loop .ack
 ; UART-only cards can accept data without issuing an ACK.
.ready:
 mov byte [mt_ready],1
 ret
mt_send:
 cmp byte [mt_ready],0
 je .skip
 mov ah,al
 mov dx,331h
 mov cx,2048
.wait:
 in al,dx
 test al,40h
 jz .write
 loop .wait
 mov byte [mt_ready],0
.skip:
 ret
.write:
 dec dx
 mov al,ah
 out dx,al
 ret
; Separate gates let a launch, a delivery and a pickup overlap. Use
; running status only inside a pair, never across music packets.
mt_release:
 mov byte [mt_left+bx],0
 mov al,89h
mt_pair:
 push si
 mov si,bx
 shl si,1
 shl si,1
 add si,mt_layers
 call mt_send
%rep 2
 lodsb
 call mt_send
 lodsb
 call mt_send
%endrep
 pop si
 ret
mt_tick:
 mov ax,[ticks]
 mov dx,ax
 sub ax,[mt_time]
 jz .done
 mov [mt_time],dx
 cmp byte [mt_any],0
 je .done
 push bx
 mov byte [mt_any],0
 xor bx,bx
.slot:
 cmp byte [mt_left+bx],0
 je .next
 or ah,ah
 jnz .expire
 sub [mt_left+bx],al
 jbe .expire
 mov byte [mt_any],1
 jmp .next
.expire:
 push ax
 call mt_release
 pop ax
.next:
 inc bx
 cmp bx,4
 jb .slot
 pop bx
.done:
 ret
effects_stop:
 cmp byte [device],4
 jne .pc
 cmp byte [mt_ready],0
 je .done
 xor bx,bx
.release:
 cmp byte [mt_left+bx],0
 je .next
 call mt_release
.next:
 inc bx
 cmp bx,4
 jb .release
 mov bl,0b1h
.silence:
 mov al,bl
 call mt_send
 mov al,123
 call mt_send
 xor al,al
 call mt_send
 inc bl
 cmp bl,0bah
 jb .silence
 mov dx,331h
 mov al,0ffh
 out dx,al
 ret
.pc:
 cmp byte [device],5
 jne .onlypc
 call tandy_off
 jmp .gate
.onlypc:
 cmp byte [device],1
 jne .fm
.gate:
 in al,61h
 and al,0fch
 or al,[gate]
 out 61h,al
 ret
.fm:
 cmp byte [device],3
 je .rhythm
 cmp byte [device],2
 jne .done
.rhythm:
 mov ax,00bdh
 call opl
.done:
 ret
