; Pack village graphics once, after the title leaves the scratch page.
; The first 18 bytes of each house contain art. The final 3 erase the trail.
cache_seg dw 0
cache_init:
 cmp byte [video],5
 je .ega
 cmp byte [video],6
 jne .done
 push es
 mov ax,[fx_seg]
 add ax,0c00h
 mov [cache_seg],ax
 mov es,ax
 push ds
 mov ds,[art_seg]
 mov si,W_H0
 xor di,di
 mov bx,rg_table
 mov cx,6*HOME_SIZE
.pair:
 call pack_plus
 mov [es:di+6*HOME_SIZE],ah
 stosb
 loop .pair
 pop ds
 pop es
.done:
 ret
.ega:
 ; 12 stamps (six homes at two alignments) in the hidden half of
 ; a 64K EGA. Write mode 1 later copies all four planes in one pass.
 xor di,di
 xor ax,ax
 mov cx,16000
 rep stosw
 xor bx,bx
.slots:
 push bx
 mov ax,bx
 shr ax,1
 mov dx,HOME_SIZE
 mul dx
 mov si,homes
 add si,ax
 mov ax,bx
 and ax,3
 mov dl,20
 mul dl
 mov di,ax
 mov ax,bx
 and ax,1
 add di,ax
 shr bx,1
 shr bx,1
 mov ax,44
 mul bl
 mov bx,ax
 mov dx,2c12h
 mov al,3
 call strided
 pop bx
 inc bx
 cmp bx,12
 jb .slots
 mov word [adapter_seg],0a200h
 xor di,di
 xor bx,bx
 mov dx,8450h
 call output_rect
 mov word [adapter_seg],0a000h
 ret

; Cache offset at x=0 for each EGA stamp.
stamp:
%assign q 0
%rep 12
 dw 8192+(q/4)*1760+(q & 3)*10
%assign q q+1
%endrep

cached_band:
 push es
 mov es,[adapter_seg]
 ; The cached stamps include a blank trailing edge. For an ordinary
 ; scroll it erases the previous position, leaving all gaps untouched.
 ; A shifted EGA stamp has just one spare column on its right.
 cmp byte [skipped],0
 jne .clear
 cmp byte [state],1
 jne .clear
 cmp byte [video],6
 je .start
 cmp word [speed],1
 jbe .ega
.clear:
 mov di,70*80
 xor ax,ax
 mov cx,880
 rep stosw
 cmp byte [video],5
 je .ega
 mov di,70*80+8192
 mov cx,880
 rep stosw
 mov di,70*80+16384
 mov cx,880
 rep stosw
 mov di,70*80+24576
 mov cx,880
 rep stosw
 jmp .start
.ega:
 mov ax,0105h
 mov dx,3ceh
 out dx,ax
.start:
 mov bp,house
.house:
 cmp word [bp+2],TOTAL
 ja .next
 mov di,[bp]
 sub di,9
 cmp di,80
 jge .next
 cmp di,-HOME_WIDTH
 jle .next
 mov ax,bp
 sub ax,house
 cmp word [bp+4],0
 je .offset
 add ax,18
.offset:
 push bp
 cmp byte [video],5
 jne .plus
 mov bl,6
 div bl
 shl ax,1
 shl ax,1
 sar di,1
 jnc .even
 add ax,2
.even:
 mov bx,ax
 mov si,[stamp+bx]
 mov cx,10
 mov dx,40
 call .clip
 add di,5600
 push ds
 push es
 pop ds
 mov bp,44
.erow:
 push cx
 push si
 push di
 rep movsb
 pop di
 pop si
 pop cx
 add di,40
 add si,40
 dec bp
 jnz .erow
 pop ds
 jmp .painted
.plus:
 mov bx,HOME_SIZE/6
 mul bx
 mov si,ax
 mov cx,HOME_WIDTH
 mov dx,80
 call .clip
 add di,5600
 push ds
 mov ds,[cache_seg]
 mov bp,22
.prow:
 push cx
 push si
 push di
 rep movsb
 pop di
 pop si
 pop cx
 push cx
 push si
 push di
 add di,16384
 add si,6*HOME_SIZE
 rep movsb
 pop di
 pop si
 pop cx
 add si,21
 xor di,8192
 test di,8192
 jnz .prow
 add di,80
 dec bp
 jnz .prow
 pop ds
.painted:
 pop bp
.next:
 add bp,6
 cmp bp,canex
 jae .end
 jmp .house
.end:
 pop es
 cmp byte [video],5
 jne .actors
 mov dx,3ceh
 mov ax,0005h
 out dx,ax
.actors:
 ; A falling parcel can extend below the skyline outside the house.
 mov si,boxes
.box:
 cmp word [si+6],0
 je .advance
 mov bx,[si+2]
 cmp bx,130
 jbe .advance
 mov di,[si]
 mov dx,0a04h
 call output_rect
.advance:
 add si,8
 cmp si,delay
 jb .box
 ret
.clip:
 test di,di
 jns .right
 add cx,di
 sub si,di
 xor di,di
 ret
.right:
 sub dx,di
 cmp cx,dx
 jbe .ret
 mov cx,dx
 ret

.ret:
 ret
