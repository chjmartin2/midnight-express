; DOS startup. SLEIGH 23 bypasses both pages for emulator launchers.
video db 2
no_snow db 0
vpage db 'VIDEO  /  1 OF 2',0
 db '1   CGA Composite (Old)',0
 db '2   CGA Composite (New)',0
 db '3   CGA 160x100 RGB',0
 db '4   Tandy     160 x 200',0
 db '5   EGA/VGA   320 x 200',0
 db '6   Plantronics ColorPlus',0
 db '7   CGA 160x100 RGB NO SNOW',0
 db 'Enter  New CGA     Esc  Exit',0,0
apage db 'SOUND  /  2 OF 2',0
 db '1   PC Speaker',0
 db '2   AdLib',0
 db '3   Sound Blaster',0
 db '4   MT-32 music + effects',0
 db '5   Tandy PSG',0
 db 'Center pad/stick before choice',0
 db 'Enter  Blaster     Esc  Back',0,0
heading db '*   M I D N I G H T   *',0
 db '      E X P R E S S',0,0

setup:
 cmp byte [80h],3
 jb .video
 mov ax,[82h]
 sub ax,3030h
 cmp al,1
 jb .video
 cmp al,7
 ja .video
 cmp ah,1
 jb .video
 cmp ah,5
 ja .video
 mov [video],al
 mov [device],ah
 jmp .selected
.video:
 mov si,vpage
 call .page
.vkey:
 xor ah,ah
 int 16h
 cmp al,27
 jne .v
 mov ax,3
 int 10h
 mov ax,4c00h
 int 21h
.v:
 cmp al,13
 jne .num
 mov al,'2'
.num:
 sub al,'1'
 cmp al,6
 ja .vkey
 inc al
 mov [video],al
 mov si,apage
 call .page
.akey:
 xor ah,ah
 int 16h
 cmp al,27
 je .video
 cmp al,13
 jne .snd
 mov al,'3'
.snd:
 sub al,'1'
 cmp al,4
 ja .akey
 inc al
 mov [device],al
.selected:
 ; Keep all adapter dispatch on the original six hardware IDs.
 cmp byte [video],7
 jne .ready
 mov byte [video],3
 mov byte [no_snow],1
.ready:
 ret
.page:
 push si
 mov ax,3
 int 10h
 mov ah,1
 mov cx,2000h
 int 10h
 mov ax,0b800h
 mov es,ax
 mov di,160*2+40
 mov dx,21
.bg:
 mov cx,40
 mov ax,1120h
 rep stosw
 add di,80
 dec dx
 jnz .bg
 mov di,160*3+56
 mov si,heading
 mov ah,1eh
 call .lines
 pop si
 mov di,160*6+52
 mov ah,1bh
.lines:
 push di
.char:
 lodsb
 or al,al
 jz .eol
 stosw
 jmp .char
.eol:
 pop di
 add di,320
 mov ah,1fh
 cmp byte [si],'E'
 jne .test
 mov ah,1ah
.test:
 cmp byte [si],0
 jne .lines
 ret
