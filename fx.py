"""Pack existing local UI sound recordings for the DOS release."""
from pathlib import Path
import struct, subprocess, os
from array import array

def pack(paths):
    header=bytearray()
    body=bytearray()
    pit=bytearray()
    for path in paths:
        buf=array('h',subprocess.check_output(['ffmpeg','-v','error','-i',str(path),
              '-ac','1','-ar','8000','-f','s16le','-']))
        peak=max(map(abs,buf))
        assert peak>0
        hot=[i for i,a in enumerate(buf) if abs(a)>peak*.018]
        buf=buf[max(0,hot[0]-30):hot[-1]+100]
        pcm=bytes(round(128+116*x/peak*min(1,i/12,(len(buf)-i)/64)) for i,x in enumerate(buf))
        # Each PC speaker register value follows 1/60 second of the source.
        # Count rising zero crossings within a moving window. Gate quiet tails.
        for i in range(0,len(buf),133):
            part=buf[max(0,i-40):i+173]
            n=sum(x<=0<y for x,y in zip(part,part[1:]))
            period=round(1193182*len(part)/(8000*n)) if n and max(map(abs,part))>peak*.04 else 0
            pit.extend(struct.pack('<H',period))
            if (i//133)==30:break
        pit+=b'\xff'*(64-len(pit)%64)
        print(path.name,len(pcm),'samples')
        header.extend(struct.pack('<HH',16+len(body),len(pcm)-1))
        body.extend(pcm)
    assert len(header)==16 and len(body)+16<=16384
    assert len(pit)==256
    Path('build/pit.bin').write_bytes(pit)
    Path('build/SLEIGH.FX').write_bytes(header+body)
if __name__=='__main__':
    import sys
    pack([Path(p) for p in sys.argv[1:]] if len(sys.argv)>1 else
        [Path(os.environ['WINDIR'])/'Media'/name for name in
         ['Windows Navigation Start.wav','ding.wav','Windows Information Bar.wav','Windows Recycle.wav']])
