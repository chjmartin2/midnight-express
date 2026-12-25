"""Build in place. The optional four arguments are existing sound recordings."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import shutil, subprocess, sys, os
from disk import disk
import art, tables, wide_art
root=Path(__file__).resolve().parent
source=Path(sys.argv[1]).resolve() if sys.argv[1:] else None
os.chdir(root)
build=Path('build')
build.mkdir(exist_ok=True)
release=Path('release')
release.mkdir(exist_ok=True)
if not source:raise SystemExit('Pass the path to slayride.mid, then optionally four effects')
subprocess.run([sys.executable,'score.py',source],check=True)
art.build()
tables.build()
wide_art.build()
subprocess.run([sys.executable,'fx.py',*sys.argv[2:]],check=True)
nasm=shutil.which('nasm') or Path.home()/'AppData/Local/bin/NASM/nasm.exe'
subprocess.run([nasm,'-f','bin','-l',build/'listing.txt','game.asm','-o',build/'SLEIGH.COM'],check=True)
assert (build/'SLEIGH.COM').stat().st_size<0xf000
media={name:(build/name).read_bytes() for name in ('SLEIGH.COM','SLEIGH.FX','TITLE.320','SKY.320','ART.320')}
media['PLAY.TXT']=Path('PLAY.TXT').read_text().replace('\n','\r\n').encode('ascii')
for name in ('NIGHT.PIT','NIGHT.MT','NIGHT.OPL','NIGHT.PSG'):
    track=(build/name).read_bytes()
    assert 0<len(track)<65536
    if name.endswith('PIT'):
        assert len(track)%2==0
        duration=len(track)//2
    else:
        i=total=0
        while i<len(track):
            assert track[i] and i+1<len(track)
            total+=track[i]
            i+=2+(2 if name.endswith('OPL') else 1)*track[i+1]
        assert i==len(track) and total==duration
    media[name]=track
images={360:'NIGHT360.IMG',720:'NIGHT720.IMG'}
for kib,img in images.items():
    disk(release/img,media,kib=kib)
    packed=(release/img).read_bytes()
    assert len(packed)==kib*1024
    spf={360:2,720:3}[kib]
    assert packed[21]==packed[512]=={360:253,720:249}[kib]
    fatend=512+spf*512
    rootpos=fatend+spf*512
    first=rootpos+3584
    assert packed[512:fatend]==packed[fatend:rootpos]
    used=set()
    for n,(name,data) in enumerate(media.items()):
        start=rootpos+n*32
        entry=packed[start:start+32]
        assert int.from_bytes(entry[28:32],'little')==len(data)
        cluster=int.from_bytes(entry[26:28],'little')
        found=bytearray()
        while cluster<4088:
            assert 2<=cluster<2+(len(packed)-first)//1024 and len(found)<len(data)
            assert cluster not in used
            used.add(cluster)
            a=first+(cluster-2)*1024
            found+=packed[a:a+1024]
            p=512+cluster*3//2
            cluster=(int.from_bytes(packed[p:p+2],'little')>>(4*(cluster%2)))&4095
        assert found[:len(data)]==data
        (release/name).write_bytes(data)
    print(img, 'free KiB', (len(packed)-first)//1024-len(used))
for name in ('PLAY.CMD','SLEIGH.CONF'):
    (release/name).write_bytes(Path(name).read_text().replace('\n','\r\n').encode('ascii'))
package=release/'Midnight-Express.zip'
with ZipFile(package,'w',compression=ZIP_DEFLATED) as z:
    for name in (*media,'PLAY.CMD','SLEIGH.CONF',*images.values()):
        z.write(release/name,name)
with ZipFile(package) as z:
    assert z.testzip() is None
    for name in z.namelist():assert z.read(name)==(release/name).read_bytes()
print('Verified ZIP and 360/720 KiB disks',list(media))
