"""DOSBox Staging checks for hardware selections, VRAM and RGB legibility."""
import os, sys, shutil, subprocess
from pathlib import Path
from PIL import Image

root=Path(__file__).resolve().parent
os.chdir(root)
work=root/'build'
nasm=shutil.which('nasm') or Path.home()/'AppData/Local/bin/NASM/nasm.exe'
dosbox=Path(os.environ['ProgramFiles'])/'DOSBox Staging/DOSBox.exe'
rom=Path.home()/'AppData/Local/DOSBox/mt32-roms'
env=dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
rate='--rate' in sys.argv
frames_only='--frames' in sys.argv
replay=rate or frames_only or '--modes' in sys.argv
defines=['-DPLANAR_TEST']
if rate:defines.append('-DRATE')
if replay:
    from mode_preview import controls
    (work/'moves.bin').write_bytes(controls(169))
    defines.append('-DMODE_REPLAY')
code=Path('game.asm').read_text().replace('enter_title:\n call wait_enter','enter_title:\n call smoke_start')
if replay:
    audio=Path('audio.inc').read_text().replace('sound:\n','sound:\n mov [replay_fx],bx\n')
    code=code.replace('%include "audio.inc"',audio)
code=code.replace('main:\n call wait_frame','main:\n jmp smoke_run\n call wait_frame')
code+='\n%include "smoke.inc"\n'
# Also exercise both menu pages by queueing keystrokes in the BIOS ring.
menu=""" push es
 mov ax,40h
 mov es,ax
 mov word [es:1ah],1eh
 mov word [es:1ch],26h
 mov word [es:1eh],0231h
 mov word [es:20h],011bh
 mov word [es:22h],1c0dh
 mov word [es:24h],1c0dh
 pop es
 call setup"""
menus={'menu':'23','menu3':'33','menu7':'73'}
programs={'check':code}
if not replay:
    for key in menus:
        keys=menu
        if key!='menu':
            # Select the opposite RGB mode first and use Escape to go back.
            first,last=('0837h','0433h') if key=='menu3' else ('0433h','0837h')
            keys=keys.replace('0231h',first).replace('22h],1c0dh','22h],'+last)
        programs[key]=code.replace(' call setup',keys)
for name,src in programs.items():
    (work/(name+'.asm')).write_text(src)
    subprocess.run([nasm,*defines,'-f','bin',work/(name+'.asm'),'-o',work/(name+'.com')],check=True)
conf=Path('SLEIGH.CONF').read_text().replace("cycles=1200","cycles=4000" if rate else "cycles=8000")
(work/'smoke.conf').write_text(conf+'\n[sdl]\noutput=texture\ntexture_renderer=software\n')
def launch(case):
    menu=case in menus
    selected,a=map(int,menus.get(case,case))
    v=3 if selected==7 else selected
    machine={4:'tandy',5:os.environ.get('SLEIGH_EGA_MACHINE','ega')}.get(v,'cga')
    args=[dosbox,'--noprimaryconf','--nolocalconf','-conf','smoke.conf']
    for item in ['speaker tandy='+('psg' if a==5 else 'off'),'dosbox machine='+machine,'composite composite='+('on' if v<3 else 'off'),
                 'composite era='+('old' if v==1 else 'new'),'midi mpu401='+('uart' if a==4 else 'none'),
                 'midi mididevice='+('mt32' if a==4 else 'none'),'mt32 romdir='+str(rom)]:
        args+=['-set',item]
    for command in ['mount c .','c:',(case+'.com' if menu else 'check.com '+case),'exit']:
        args+=['-c',command]
    data=work/'CHECK.BIN'
    data.unlink(missing_ok=True)
    with (work/f'smoke{case}.log').open('w') as log:
        subprocess.run(args,env=env,cwd=work,stderr=log,stdout=log,timeout=90 if replay else 20,
                       creationflags=subprocess.CREATE_NO_WINDOW,check=True)
    logs=(work/f'smoke{case}.log').read_text(errors="replace")
    assert 'replacing SB2' not in logs and 'ERROR' not in logs
    if a==2:assert 'OPL: Running OPL2' in logs
    if a==4:assert 'MT32: Initialised' in logs
    if rate:
        ticks=int.from_bytes(data.read_bytes()[-2:],'little')
        print(case, ticks,'PIT ticks for 169 uncapped steps',flush=True)
        return
    if replay:
        data.replace(work/f'mode{case[0]}.bin')
        return
    raw=data.read_bytes()
    data.replace(work/f'last{case}.bin')
    length=int.from_bytes(raw[-4:-2],'little')
    cursor=int.from_bytes(raw[-2:],'little')
    stream=['','NIGHT.PIT','NIGHT.OPL','NIGHT.OPL','NIGHT.MT','NIGHT.PSG'][a]
    assert length==(work/stream).stat().st_size and 0<cursor<length,(case,length,cursor)
    if a==5:assert 'TANDY: Initialised audio card' in logs
    raw=raw[:-4]
    assert raw[-4:]==bytes([selected,a,a==3,a==4]),(case,raw[-4:])
    per={5:32000,6:32768}.get(v,16384)
    refsize=32000 if v>=5 else 16384
    frames=7 if v>=5 else 4
    assert len(raw)==frames*(refsize+per)+4
    for f in range(frames):
        start=f*(refsize+per)
        ref=raw[start:start+refsize]
        actual=raw[start+refsize:start+refsize+per]
        def row(y):return 8192*(y%2)+80*(y//2)
        if v>=5:
            if f==0:assert ref==(work/'TITLE.320').read_bytes()
            if f in (3,4,6):
                symbol={3:'W_P3',4:'W_P4',6:'W_SUN'}[f]
                offsets={line.split()[1]:int(line.split()[2]) for line in (work/'wide.inc').read_text().splitlines()}
                x,y,w,h=(48,20,64,82) if f==6 else (16,78,128,44)
                region=b''.join(ref[160*j+x:160*j+x+w] for j in range(y,y+h))
                start=offsets[symbol]
                assert region==(work/'ART.320').read_bytes()[start:start+w*h],symbol
            logical=[[c for x in ref[160*y:160*(y+1)] for c in (x>>4,x&15)] for y in range(200)]
        if v==3:
            indexes=list(range(0,200,2))
            if not f:
                indexes[53:69]=[*range(112,117),118,*range(120,125),126,*range(128,133)]
            else:
                indexes[:12]=[*range(2,7),7,*range(10,15),18]
                indexes[95:]=range(192,197)
            pixels=[]
            for i in range(100):
                for x in range(80):
                    offset=i*160+x*2
                    assert actual[offset]==222
                    byte=actual[offset+1]
                    pixels.extend([byte>>4,byte&15])
                    y=indexes[i]
                    if f==3 and 8<=x<72:
                        if 48<=i<53:y=i+51
                        if 54<=i<59:y=i+56
                    assert byte==ref[row(y)+x],(case,f,i,x,y,byte,ref[row(y)+x])
            pic=Image.new('P',(160,100))
            pic.putpalette(bytes.fromhex('000000 0000aa 00aa00 00aaaa aa0000 aa00aa aa5500 aaaaaa 555555 5555ff 55ff55 55ffff ff5555 ff55ff ffff55 ffffff'))
            pic.putdata(pixels)
            pic.resize((640,480),Image.Resampling.NEAREST).convert('RGB').save(work/f'rgb{f}.png')
        elif v==5:
            for y,line in enumerate(logical):
                for x,c in enumerate(line):
                    pos=y*40+x//8
                    shift=7-x%8
                    for plane in range(4):
                        pair=actual[8000*plane+pos]>>shift&1
                        assert pair==(c>>plane&1),(case,f,x,y,plane,c,pair)
        elif v==6:
            for y,line in enumerate(logical):
                for x,c in enumerate(line):
                    pos=row(y)+x//4
                    shift=6-2*(x%4)
                    lo=actual[pos]>>shift&3
                    hi=actual[pos+16384]>>shift&3
                    assert lo==((c&2)+(c>>2&1)) and hi==((c>>2&2)+(c&1)),(case,f,x,y,c,lo,hi)
        else:
            assert ref==actual
            if f==0:
                packed=(work/'title.bin').read_bytes()
                lut={1:'old',4:'rgbi'}.get(v)
                if lut:packed=packed.translate((work/(lut+'.bin')).read_bytes())
                assert b''.join(ref[row(y):row(y)+80] for y in range(200))==packed
    print(case,'passed',flush=True)
if replay:
    from mode_preview import movie
    for v in list(map(int,sys.argv[2:])) or range(1,8 if rate or frames_only else 7):
        launch(f'{v}1' if rate else f'{v}3')
        if frames_only:
            from mode_preview import decode
            if v==7:assert (work/'mode3.bin').read_bytes()==(work/'mode7.bin').read_bytes()
            else:decode(work,v)
            print(v,'replay passed',flush=True)
    if not (frames_only or rate):movie(work)
else:
    for case in sys.argv[1:] or list(menus)+[f'{v}{a}' for v in range(1,8) for a in range(1,6)]:
        launch(case)


