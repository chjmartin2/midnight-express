"""Make a DOS data disk, optionally using a private 360K boot template for tests."""
from pathlib import Path
from struct import pack_into
def disk(path, files, boot=None, kib=360):
    assert kib in (360,720) and (not boot or kib==360)
    sectors,descriptor,spf={360:(720,0xfd,2),720:(1440,0xf9,3)}[kib]
    rootpos=512*(1+2*spf)
    data_start=rootpos+112*32
    limit=2+(kib*1024-data_start)//1024
    b=bytearray(Path(boot).read_bytes()) if boot else bytearray(kib*1024)
    assert len(b)==kib*1024
    if not boot:
        b[:11]=b'\xeb\x3c\x90SLEIGH  '
        pack_into('<HBHBHHBHHH',b,11,512,2,1,2,112,sectors,descriptor,spf,9,2)
        b[512:515]=bytes([descriptor,255,255])
        b[62:66]=bytes([0xcd,0x18,0xeb,0xfc])
        b[510:512]=bytes([85,170])
    def fat(n,v=None):
        p=512+n*3//2
        s=4*(n%2)
        w=b[p]+256*b[p+1]
        if v is not None:pack_into('<H',b,p,(w&~(4095<<s))|v<<s)
        return (w>>s)&4095
    if boot:
        p=b.index(b'AUTOEXECBAT',rootpos,data_start)
        a=data_start+(int.from_bytes(b[p+26:p+28],'little')-2)*1024
        cmd=b'@SLEIGH 21\r\n'
        b[a:a+len(cmd)]=cmd
        pack_into('<I',b,p+28,len(cmd))
    for name,data in files.items():
        p=next(i for i in range(rootpos,data_start,32) if b[i] in (0,229))
        root,_,ext=name.partition('.')
        b[p:p+32]=bytes(32)
        b[p:p+11]=f'{root:8}{ext:3}'.encode()
        b[p+11]=32
        clusters=[n for n in range(2,limit) if not fat(n)][:((len(data)+1023)//1024)]
        assert len(data)<=1024*len(clusters)
        pack_into('<HHHI',b,p+22,0,46*512+12*32+24,clusters[0],len(data))
        for i,n in enumerate(clusters):
            fat(n,clusters[i+1] if i+1<len(clusters) else 4095)
            part=data[1024*i:1024*(i+1)]
            a=data_start+(n-2)*1024
            b[a:a+len(part)]=part
    b[512+spf*512:rootpos]=b[512:512+spf*512]
    Path(path).write_bytes(b)
if __name__=='__main__':
    import sys
    media={f.name:f.read_bytes() for f in map(Path,sys.argv[3:])}
    disk(sys.argv[1],media,sys.argv[2] if sys.argv[2]!='-' else None)

