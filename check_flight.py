"""Script game-port pulses through title, gameplay, pause, loss and retry."""
from pathlib import Path
import os, shutil, subprocess as sp
from mode_preview import controls

root=Path(__file__).resolve().parent
os.chdir(root)
work=root/'build'/'flighttest'
work.mkdir(exist_ok=True)
nasm=shutil.which('nasm') or Path.home()/'AppData/Local/bin/NASM/nasm.exe'
dosbox=Path(os.environ['ProgramFiles'])/'DOSBox Staging/DOSBox.exe'
rom=Path.home()/'AppData/Local/DOSBox/mt32-roms'
(work/'pad.bin').write_bytes(controls(120))
port=Path('joystick.inc').read_text().replace(' out dx,al',' mov word [pulse],0').replace(' in al,dx',' call pins')
port=port.replace('joy_buttons:\n','joy_buttons:\n call drive\n')
game=Path('game.asm').read_text().replace('%include "joystick.inc"',port)
audio=Path('audio.inc').read_text().replace('sound:\n','sound:\n inc byte [observed+bx]\n')
game=game.replace('%include "audio.inc"',audio)
game=game.replace(' call audio_stop',' call audio_stop\n call report')
game+="""
pulse dw 0
width_y dw 56
sw db 0f0h
plan incbin "build/flighttest/pad.bin"
observed times 4 db 0
pausetest db 0
retrytest db 0
readytest db 0
cursor dw 0
output db 'FLIGHT.BIN',0
pins:
 push cx
 mov cx,[pulse]
 mov al,[sw]
 cmp cx,40
 jae .y
 or al,1
.y:
 cmp cx,[width_y]
 jae .done
 or al,2
.done:
 inc word [pulse]
 pop cx
 ret
drive:
 mov byte [sw],0f0h
 mov word [width_y],56
 cmp byte [state],0
 jne .play
 cmp word [ticks],1084
 jb .end
 mov byte [sw],0e0h
.end:
 ret
.play:
 cmp byte [state],4
 jne .again
 mov byte [sw],0b0h
 mov byte [retrytest],1
 ret
.again:
 cmp byte [state],1
 jne .paused
 cmp byte [retrytest],0
 je .run
 cmp word [frame],3
 jb .end
 mov byte [keys+1],1
 ret
.paused:
 cmp byte [state],2
 jne .end
 mov byte [pausetest],2
 mov byte [sw],70h
 ret
.run:
 mov bx,[frame]
 cmp bx,42
 jne .plan
 ; Hold the virtual switch until the game sees it. Service may run
 ; multiple times before the next 60 Hz controller sample.
 cmp byte [pausetest],2
 je .plan
 mov byte [sw],0d0h
 mov byte [pausetest],1
 ret
.plan:
 cmp bx,120
 jae .end
 mov al,[plan+bx]
 test al,1
 jz .down
 mov word [width_y],10
.down:
 test al,2
 jz .fire
 mov word [width_y],100
.fire:
 test al,4
 jz .end
 mov byte [sw],0e0h
 ret
report:
 mov ax,[track_pos]
 mov [cursor],ax
 mov al,[mt_ready]
 mov [readytest],al
 mov dx,output
 xor cx,cx
 mov ah,3ch
 int 21h
 mov bx,ax
 mov dx,observed
 mov cx,9
 mov ah,40h
 int 21h
 mov ah,3eh
 int 21h
 ret
"""
(work/'flight.asm').write_text(game)
sp.run([nasm,'-f','bin',work/'flight.asm','-o',work/'flight.com'],check=True)
shutil.copyfile(root/'build'/'NIGHT.MT',work/'NIGHT.MT')
(work/'flight.conf').write_text(Path('SLEIGH.CONF').read_text()+
    '\n[sdl]\noutput=texture\ntexture_renderer=software\n')
args=[dosbox,'--noprimaryconf','--nolocalconf','-conf','flight.conf']
for setting in ('dosbox machine=tandy','midi mpu401=uart','midi mididevice=mt32','mt32 romdir='+str(rom)):
    args+=['-set',setting]
for command in ('mount c .','c:','flight.com 44','exit'):args+=['-c',command]
result=work/'FLIGHT.BIN'
result.unlink(missing_ok=True)
env=dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
with (work/'flight.log').open('w') as log:
    sp.run(args,cwd=work,env=env,stdout=log,stderr=log,creationflags=sp.CREATE_NO_WINDOW,timeout=55,check=True)
data=result.read_bytes()
print('Launch, delivery, cane, crash',list(data[:4]),'pause, retry, MPU',list(data[4:7]),'song cursor',int.from_bytes(data[7:],'little'))
assert len(data)==9 and all(data[:4]) and data[4:7]==bytes([2,1,1]) and int.from_bytes(data[7:],'little')>1000
