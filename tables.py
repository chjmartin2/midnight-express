"""Translate pairs of logical dots into the individual adapter layouts."""
from pathlib import Path
from struct import pack

RGBI = [0,2,1,11,4,8,5,9,6,3,7,10,12,14,13,15]
# Brighter phase patterns for the early IBM composite output.
OLD = [0,9,3,3,6,5,6,7,8,9,10,11,12,13,14,15]

def build():
    def save(name,data):
        Path('build/'+name+'.bin').write_bytes(bytes(data))
    def pairs(colors):
        return [16*a+b for a in colors for b in colors]
    save('rgbi',pairs(RGBI))
    save('old',pairs(OLD))
    # Each input byte supplies two independent RGBI dots.
    save('ega',[(2 if a&bit else 0)+(1 if b&bit else 0)
                for bit in (1,2,4,8) for a in range(16) for b in range(16)])
    for name,high,low in [('rg',2,4),('ib',8,1)]:
        colors=[(2 if x&high else 0)+(1 if x&low else 0) for x in range(16)]
        nibble=[4*a+b for a in colors for b in colors]
        save(name,[v<<4 for v in nibble]+nibble)
    # 100 RGB character rows. Sample all 5 lines of each small label.
    def rows(name,src):
        save(name,b''.join(pack('<H',y//2*80+(y%2)*8192) for y in src))
    title=list(range(0,200,2))
    title[53:69]=[*range(112,117),118,*range(120,125),126,*range(128,133)]
    rows('rtitle',title)
    field=list(range(0,200,2))
    field[:12]=[*range(2,7),7,*range(10,15),18]
    field[95:]=range(192,197)
    rows('rfield',field)
    panel=list(range(78,122,2))
    panel[9:14]=range(99,104)
    panel[15:20]=range(110,115)
    rows('rpanel',panel)

