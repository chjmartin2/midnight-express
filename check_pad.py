"""DOSBox test for the DOS game port path. Replace only the port pins.
Run after build.py. Uses the actual 8086 polling loop and game logic.
"""
import os, shutil, subprocess as sp
from pathlib import Path

root=Path(__file__).resolve().parent
os.chdir(root)
work=root/'build'/'padtest'
work.mkdir(exist_ok=True)
nasm=shutil.which('nasm') or Path.home()/'AppData/Local/bin/NASM/nasm.exe'
dosbox=Path(os.environ['ProgramFiles'])/'DOSBox Staging/DOSBox.exe'
env=dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
port=Path('joystick.inc').read_text().replace(' out dx,al',' mov word [sample],0').replace(' in al,dx',' call read_pins')
game=Path('game.asm').read_text().replace('%include "joystick.inc"',port)
game=game.replace('jmp start','jmp pad_test',1)
# wait_enter calls idle before sampling the start edge. Supply a new tick
# instead of sleeping because this isolated bench does not install IRQ0.
game=game.replace('idle:\n hlt','idle:\n inc word [ticks]')
game+="""
sample dw 0
pot_x dw 40
pot_y dw 56
switches db 0f0h
read_pins:
 push cx
 mov cx,[sample]
 mov al,[switches]
 cmp cx,[pot_x]
 jae .y
 or al,1
.y:
 cmp cx,[pot_y]
 jae .end
 or al,2
.end:
 inc word [sample]
 pop cx
 ret

%macro check 3
 cmp %1,%2
 je %%ok
 mov byte [result],%3
 jmp print_result
%%ok:
%endmacro
%macro press 1
 mov byte [switches],0f0h ^ %1
 inc word [ticks]
 call joy_buttons
%endmacro
result db 0
testfile db 'PAD.BIN',0
pad_test:
 cld
 call joy_init
 check byte [joy_enabled],1,1
 call joy_axes
 check word [joy_x],0,2
 mov word [pot_x],33
 mov word [pot_y],65
 call joy_axes
 check word [joy_x],0,3
 mov word [pot_x],1
 mov word [pot_y],3
 call joy_axes
 call logic
 check word [px],9,4
 check word [py],60,5
 mov word [pot_x],80
 mov word [pot_y],104
 call joy_axes
 call logic
 check word [px],10,6
 check word [py],63,7
 mov word [pot_x],40
 mov word [pot_y],56
 call joy_axes
 mov byte [keys+48h],1
 call logic
 check word [py],60,8
 mov byte [keys+48h],0
 mov byte [switches],0e0h
 call wait_enter
 check byte [joy_edge],10h,9
 mov byte [fire],0
 press 10h
 check byte [fire],0,10
 press 0
 press 10h
 call logic
 check word [boxes+6],1,11
 press 10h
 check byte [fire],0,12
 press 0
 press 40h
 check byte [fire],1,13
 mov byte [fire],0
 press 20h
 check byte [pausekey],1,14
 mov byte [pausekey],0
 press 20h
 check byte [pausekey],0,15
 press 80h
 check byte [pausekey],1,16
 press 0
 mov byte [switches],0d0h
 call wait_enter
 check byte [joy_edge],20h,17
 mov byte [joy_cmd],25h
 press 0
 check byte [joy_enabled],0,18
 mov word [pot_x],360
 mov word [pot_y],420
 mov byte [joy_cmd],24h
 press 0
 call joy_axes
 check byte [joy_enabled],1,19
 check word [joy_x],0,20
 mov word [pot_x],720
 mov word [pot_y],1
 call joy_axes
 check word [joy_x],0ff01h,21
 mov word [pot_x],0ffffh
 call joy_axes
 check byte [joy_enabled],0,22
 check word [joy_x],0,23
 call joy_init
 check byte [joy_enabled],0,24
 mov word [pot_x],0
 mov word [pot_y],0
 call joy_init
 check byte [joy_enabled],0,25
 mov word [pot_x],20
 mov word [pot_y],20
 mov byte [switches],30h
 call joy_init
 mov byte [pausekey],0
 press 0c0h
 check byte [pausekey],0,26
 check byte [fire],0,27
 press 0d0h
 check byte [fire],1,28
print_result:
 mov dx,testfile
 xor cx,cx
 mov ah,3ch
 int 21h
 mov bx,ax
 mov dx,result
 mov cx,1
 mov ah,40h
 int 21h
 mov ah,3eh
 int 21h
 mov ax,4c00h
 int 21h
"""
(work/'pad.asm').write_text(game)
sp.run([nasm,'-f','bin',work/'pad.asm','-o',work/'pad.com'],check=True)
for speed in (1200,8000):
    (work/'pad.conf').write_text(Path('SLEIGH.CONF').read_text().replace('cycles=1200',f'cycles={speed}')+
        '\n[sdl]\noutput=texture\ntexture_renderer=software\n')
    run=[dosbox,'--noprimaryconf','--nolocalconf','-conf','pad.conf']
    for command in ('mount c .','c:','pad.com','exit'):run+=['-c',command]
    result=work/'PAD.BIN'
    result.unlink(missing_ok=True)
    with (work/'pad.log').open('w') as log:
        sp.run(run,cwd=work,env=env,stdout=log,stderr=log,creationflags=sp.CREATE_NO_WINDOW,timeout=15,check=True)
    assert result.read_bytes()==b'\0',f'Failed game-port check {result.read_bytes()}'
    print('28 controller checks passed, cycles',speed)
