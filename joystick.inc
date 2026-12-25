; First IBM-compatible game port. Axis timing is relative to the measured
; center, so there is no table of CPU speeds. Never mask timer or audio IRQs.
joy_enabled db 0
joy_cmd db 0
joy_down db 0
joy_edge db 0
joy_when dw -1
joy_bound dw 0
joy_xlo dw 0
joy_xhi dw 0
joy_ylo dw 0
joy_yhi dw 0
joy_x db 0                 ; -1 / 0 / +1
joy_y db 0

joy_disable:
 mov byte [joy_enabled],0
 mov word [joy_x],0
 mov byte [joy_down],0
 mov byte [joy_edge],0
 ret

; Each charge starts both RC timers. Count high samples for X and Y in
; the same constant-time loop. Return CF on a floating or stuck line.
joy_read:
 mov dx,201h
 mov cx,[joy_bound]
 xor bx,bx
 xor si,si
 xor al,al
 out dx,al
.sample:
 in al,dx
 test al,3
 jz .done
 shr al,1
 adc bx,0
 shr al,1
 adc si,0
 loop .sample
 stc
 ret
.done:
 clc
 ret

; A neutral stick at startup is sufficient. Use the longest of three
; readings per axis to reject undercounts from a keyboard or clock IRQ.
joy_init:
 call joy_disable
 mov word [joy_bound],2048
 xor di,di
 push bp
 xor bp,bp
 mov ah,3
.read:
 call joy_read
 jc .absent
 cmp bx,di
 jbe .y
 mov di,bx
.y:
 cmp si,bp
 jbe .next
 mov bp,si
.next:
 dec ah
 jnz .read
 cmp di,4
 jb .absent
 cmp bp,4
 jb .absent
 mov ax,di
 call joy_limits
 mov [joy_xlo],bx
 mov [joy_xhi],ax
 mov ax,bp
 call joy_limits
 mov [joy_ylo],bx
 mov [joy_yhi],ax
 cmp di,bp
 ja .bound
 mov di,bp
.bound:
 mov ax,di
 shl ax,1
 add ax,di
 add ax,16
 mov [joy_bound],ax
 mov byte [joy_enabled],1
 ; Ignore buttons held during detection, including unused grounded lines.
 in al,dx
 not al
 and al,0f0h
 mov [joy_down],al
.absent:
 pop bp
 ret
joy_limits:
 mov bx,ax
 mov cx,ax
 shr cx,1
 shr cx,1
 sub bx,cx
 add ax,cx
 ret

; Poll buttons once per service tick, even during the title, pause and
; retry screens. Latch new presses only, independently of the keyboard.
joy_buttons:
 xor al,al
 xchg al,[joy_cmd]
 or al,al
 jz .test
 cmp al,25h               ; K: keyboard only
 je joy_disable
 push di
 call joy_init            ; J: probe again and re-center
 pop di
.test:
 cmp byte [joy_enabled],0
 je .done
 mov ax,[ticks]
 cmp ax,[joy_when]
 je .done
 mov [joy_when],ax
 mov dx,201h
 in al,dx
 not al
 and al,0f0h
 mov ah,[joy_down]
 mov [joy_down],al
 not ah
 and ah,al
 or [joy_edge],ah
 test ah,50h              ; buttons 1 and 3
 jz .pause
 mov byte [fire],1
.pause:
 test ah,0a0h             ; buttons 2 and 4
 jz .done
 mov byte [pausekey],1
.done:
 ret

; Once per active frame, outside the timer interrupt. A timeout drops
; all controller input immediately. K and J work even without a stick.
joy_axes:
 cmp byte [joy_enabled],0
 je .done
 call joy_read
 jnc .valid
 jmp joy_disable
.valid:
 xor ax,ax
 cmp bx,[joy_xlo]
 jb .left
 cmp bx,[joy_xhi]
 jbe .vertical
 inc al
 jmp .vertical
.left:
 dec al
.vertical:
 cmp si,[joy_ylo]
 jb .up
 cmp si,[joy_yhi]
 jbe .save
 inc ah
 jmp .save
.up:
 dec ah
.save:
 mov [joy_x],ax
.done:
 ret
