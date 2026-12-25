"""Exercise the game's MT-32 path with existing factory sounds. No ROMs shipped."""
from pathlib import Path
import os, shutil, subprocess as sp
import numpy as np

root=Path(__file__).resolve().parent
os.chdir(root)
work=root/'build'/'mtcheck'
work.mkdir(exist_ok=True)
nasm=shutil.which('nasm') or Path.home()/'AppData/Local/bin/NASM/nasm.exe'
dosbox=Path(os.environ['ProgramFiles'])/'DOSBox Staging/DOSBox.exe'
rom=Path.home()/'AppData/Local/DOSBox/mt32-roms'
# Run production audio_init, IRQ0, sound, effects_tick and audio_stop.
# The only changes are a scripted event driver and a tap on the actual UART.
game=Path('game.asm').read_text()
fx=Path('effects.inc').read_text().replace(' dec dx\n mov al,ah\n out dx,al',
    ' dec dx\n mov al,ah\n out dx,al\n call log_byte')
game=game.replace('%include "audio.inc"',Path('audio.inc').read_text().replace('%include "effects.inc"',fx))
game=game.replace('enter_title:\n call wait_enter','''enter_title:
 ; Let the actual song set its part levels before isolating the effects.
 mov di,30
 call wait_until
 mov word [track_len],0
 mov word [count],0
 xor bx,bx
 mov di,36
.play:
 call wait_until
 push bx
 call sound
 pop bx
 add di,78
 inc bx
 cmp bx,4
 jb .play
 add di,60
 call wait_until
 ; Concurrent effects, fast retrigger, modulo clock wrap and exit cleanup.
 cli
 mov word [ticks],0fffeh
 xor bx,bx
 call sound
 inc bx
 call sound
 inc bx
 call sound
 inc bx
 call sound
 xor bx,bx
 call sound
 mov word [ticks],2
 call effects_tick
 mov word [ticks],6
 call effects_tick
 sti
 jmp quit
wait_until:
 push bx
.loop:
 call idle
 cmp [ticks],di
 jb .loop
 pop bx
 ret
log_byte:
 push bx
 mov bx,[count]
 mov [data+bx],al
 inc word [count]
 pop bx
 ret
count dw 0
fname db 'SENT.BIN',0
data times 512 db 0''')
game=game.replace(' call audio_stop',''' call audio_stop
 mov dx,fname
 xor cx,cx
 mov ah,3ch
 int 21h
 mov bx,ax
 mov dx,data
 mov cx,[count]
 mov ah,40h
 int 21h
 mov ah,3eh
 int 21h''')
(work/'cue.asm').write_text(game)
sp.run([nasm,'-f','bin',work/'cue.asm','-o',work/'cue.com'],check=True)
conf=Path('SLEIGH.CONF').read_text().replace('cycles=1200','cycles=4000')
shutil.copyfile(root/'build'/'NIGHT.MT',work/'NIGHT.MT')
(work/'cue.conf').write_text(conf+'\n[sdl]\noutput=texture\ntexture_renderer=software\n[mixer]\nrate=48000\nblocksize=4096\n')
args=[dosbox,'--noprimaryconf','--nolocalconf','-conf','cue.conf']
for setting in ('midi mpu401=uart','midi mididevice=mt32','mt32 romdir='+str(rom)):
    args+=['-set',setting]
for command in ('mount c .','c:','cue.com 24','exit'):args+=['-c',command]
for name in ('audio.raw','SENT.BIN'):(work/name).unlink(missing_ok=True)
env=dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='disk',SDL_DISKAUDIOFILE='audio.raw')
with (work/'cue.log').open('w') as log:
    sp.run(args,cwd=work,env=env,stdout=log,stderr=log,creationflags=sp.CREATE_NO_WINDOW,check=True,timeout=25)
assert 'MT32: Initialised' in (work/'cue.log').read_text(errors='replace')
wire=(work/'SENT.BIN').read_bytes()
assert wire[-27:]==bytes(x for c in range(1,10) for x in [0xb0+c,123,0])
events=[wire[i:i+5] for i in range(0,len(wire)-27,5)]
assert len(events)==18
layers=[events[i][1:] for i in range(0,8,2)]
keys={k for pair in layers for k in pair[::2]}
assert len(keys)==8
score=(root/'build'/'NIGHT.MT').read_bytes()
i=0
while i<len(score):
    end=i+2+score[i+1]
    i+=2
    while i<end:
        if score[i] in (0x89,0x99):assert score[i+1] not in keys
        i+=2 if score[i]>>4==12 else 3
    assert i==end
expected=[(s,k) for k in range(4) for s in (0x99,0x89)]
expected += [(0x99,k) for k in range(4)]+[(0x89,0),(0x99,0)]+[(0x89,k) for k in (0,2,1,3)]
assert events==[bytes([s])+layers[k] for s,k in expected],events
print('UART verified: all four pairs, overlap, retrigger, wrap, shutdown. Reserved keys',sorted(keys))
r=48000
x=np.fromfile(work/'audio.raw','<f4').reshape(-1,2).mean(axis=1)
assert np.isfinite(x).all()
a=np.flatnonzero(abs(x)>.002)[0]
stops=[a+round(i*1.3*r) for i in range(5)]
print('Capture seconds',len(x)/r,'first attack',a/r)
for i in range(4):
    part=x[stops[i]:stops[i+1]]
    peak=np.max(abs(part))
    print(('Launch','Delivery','Pickup','Crash')[i],round(float(peak),4))
    assert peak>.01
# Isolated capture excludes the final overlap stress test.
out=x[a-r//6:stops[4]-r//6].copy()
out[-2400:]*=np.linspace(1,0,2400)
out.tofile(work/'effects.f32')
