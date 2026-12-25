"""Draw the ROM-free pixel art and pack 4 phase-aligned CGA dots per color."""
from PIL import Image, ImageDraw
from pathlib import Path
from random import Random

# Values are literal on-wire CGA nibbles. 16 denotes a transparent pixel.
K,G,B,C,P,S,V,I,O,L,A,M,R,Y,H,W,T=range(17)
def canvas(w,h,bg=K):
    global im,d
    im=Image.new('L',(w,h),bg)
    d=ImageDraw.Draw(im)
def box(x,y,u,v,c):d.rectangle((x,y,u,v),c)
def dot(x,y,c):d.point((x,y),c)
def line(x,y,u,v,c):d.line((x,y,u,v),c)
def poly(points,c):d.polygon(points,c)
def oval(x,y,u,v,c):d.ellipse((x,y,u,v),c)
def star(x,y,r,c):
    line(x-r,y,x+r,y,c)
    line(x,y-r-1,x,y+r+1,c)
    dot(x,y,W)
font=dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!.-/+:",
"25755 65656 34443 65556 74647 74644 34553 55755 72227 11152 55655 44447 57755 57775 25552 65644 25573 65655 34216 72222 55557 55552 55775 55255 55222 71247 75557 26227 71247 71317 55711 74617 64757 71122 75757 75713 22202 00002 00700 11244 02720 02020".split()))
# Wider display capitals keep the diagonal strokes separate on a TV.
def glyph(ch,wide):
    if wide and ch=='N':return 5,[17,25,21,19,17]
    if wide and ch=='M':return 5,[17,27,21,17,17]
    if wide and ch=='I':return 3,[7,2,2,2,7]
    return 3,[int(b) for b in font.get(ch,"00000")]
def label(x,y,t,c,sx=1,sy=1):
    chars=[glyph(ch,sx>1) for ch in t]
    if x is None:x=(im.width-(sum(w+1 for w,b in chars)-1)*sx)//2
    for w,bits in chars:
        for j,b in enumerate(bits):
            for i in range(w):
                if b&(1<<(w-i-1)):box(x+i*sx,y+j*sy,x+i*sx+sx-1,y+j*sy+sy-1,c)
        x+=(w+1)*sx
def tree(x,y,h,lit=False):
    box(x-1,y-6,x+1,y,O)
    for n in range(4,0,-1):
        a=y-h+(n-1)*h//6
        b=min(y-2,a+h//2)
        r=n*h//18
        poly([(x,a),(x-r,b),(x+r,b)],K)
        poly([(x,a),(x-r+1,b-2),(x,b-3)],G if lit else B)
        line(x,a,x-r+1,b-2,I)
        if lit:
            for t in range(-r+2,r-1,3):dot(x+t,b-2-abs(t)//3,[R,Y,M][(t+n)%3])
    if lit:star(x,y-h,1,Y)
def sky(title=False):
    rng=Random(2412)
    canvas(160,200)
    for y in range(48,135):
        for x in range(160):
            if y>81 and rng.randrange(26)<(y-81)//3:dot(x,y,B)
    for i in range(112):
        x,y=rng.randrange(160),rng.randrange(1,112)
        if i<10:star(x,y,1,I)
        else:dot(x,y,rng.choice([C,W,I,S]))
    # Ice moon, mountains and a distant church
    if not title:
        oval(120,29,146,61,B)
        oval(122,31,144,59,I)
        oval(123,31,143,57,W)
        for x,y in [(127,43),(131,51),(129,48),(139,39)]:oval(x,y,x+2,y+3,I)
    for x,y,r in [(-2,96,38),(30,103,40),(57,83,43),(99,106,30),(147,89,42)]:
        poly([(x-r,137),(x,y),(x+r,137)],I)
        poly([(x,y),(x+r,137),(x-5,137),(x+2,y+15),(x-2,y+18)],C)
        poly([(x-r,137),(x-9,y+16),(x-8,y+20),(x,y+10),(x-2,y+24),(x+5,y+21),(x+r,137)],B)
        line(x,y,x-10,y+13,W)
    for i in range(50):
        x=rng.randrange(-4,160);y=rng.randrange(116,133)
        box(x,y,x+6,139,K)
        for k in range(3):dot(x+1+k*2,y+3,rng.choice([Y,O,P]))
    box(91,106,97,136,K)
    poly([(90,107),(94,92),(98,107)],K)
    line(94,91,94,97,Y);line(93,93,95,93,Y)
    oval(93,109,95,112,Y)
    for x in [1,6,13,21,32,38,62,70,81,103,115,129,135,143,156]:
        tree(x,140,rng.randrange(14,34),x in (13,70,143))
    box(0,138,159,183,K)
    box(0,184,159,199,I)
    box(0,184,159,186,W)
    for i in range(75):
        x=rng.randrange(160);y=rng.randrange(187,200)
        line(x,y,x+rng.randrange(1,6),y,rng.choice([C,W,B]))
def sleigh(frame):
    canvas(36,22,T)
    # runner and rails, sack, cap, mittens and Santa
    line(1,20,14,20,Y);line(14,20,16,18,Y)
    line(4,16,4,19,O);line(12,16,12,19,O)
    oval(0,6,6,15,O);line(2,7,1,11,Y);box(2,5,4,6,Y)
    box(6,8,11,15,R);box(8,9,9,14,W)
    oval(6,2,11,9,W);box(8,4,11,6,Y);dot(10,5,K);dot(12,6,R)
    poly([(5,3),(7,0),(10,0),(11,2)],R);line(6,3,11,3,W);dot(4,3,W)
    line(10,11,14,10,R);box(13,9,14,10,M)
    poly([(0,12),(12,14),(16,12),(14,17),(3,17)],R)
    line(1,12,12,14,Y);line(12,14,16,12,Y);line(4,17,14,17,Y)
    dot(8,15,W);dot(9,15,W)
    line(14,10,19,12,Y);line(19,12,29,9,Y)
    # Galloping reindeer
    y=frame
    for x,dx in [(23,-1),(25,1),(28,0),(29,2)]:
        dx=dx if not y else (-4 if x<26 else 4)
        line(x,13+y,x+dx,18-y,O);dot(x+dx,18-y,W)
    oval(21,9+y,29,14+y,O);line(21,10+y,20,8+y,W)
    line(23,10+y,26,10+y,Y)
    poly([(27,11+y),(29,5+y),(32,5+y),(30,12+y)],O)
    line(28,8+y,31,9+y,R);dot(30,10+y,Y)
    for x in [28,31]:
        line(x,5+y,x-2,1+y,Y);line(x-1,3+y,x-3,3+y,Y);dot(x,2+y,Y)
    box(29,4+y,32,7+y,O);box(32,6+y,34,7+y,Y)
    dot(31,5+y,W);dot(30,5+y,K);box(34,5+y,35,6+y,R)
    return im
def cane():
    canvas(10,16,T)
    for dx,col in [(0,R),(1,W),(2,W)]:
        line(1+dx,14,1+dx,3,col)
        line(1+dx,3,3+dx,1,col);line(3+dx,1,5+dx,1,col)
        line(5+dx,1,6+dx,3,col);line(6+dx,3,6+dx,5,col)
    for y in range(4,16,4):line(1,y,3,y-2,R);line(1,y+1,3,y-1,R)
    line(4,0,5,2,R);line(6,4,8,3,R);star(7,10,1,Y)
    return im
def gift():
    canvas(8,10,T)
    box(1,4,6,9,R);box(0,3,7,5,M)
    line(3,2,3,9,Y);line(4,2,4,9,Y)
    for x in (1,5):d.rectangle((x,0,x+2,2),outline=Y)
    return im
def home(n,lit):
    canvas(42,44)
    # Three blank bytes behind the house wipe its previous position.
    wall=[P,B,G][n];roof=[R,V,C][n]
    box(4,23,31,42,wall);box(5,25,30,26,K)
    box(25,12,28,22,R);box(24,12,29,14,W)
    poly([(1,24),(9,10),(26,10),(34,24)],roof)
    for i in range(3):
        line(8-i*2,13+4*i,27+i*2,13+4*i,wall)
    poly([(8,11),(18,6),(27,11),(26,13),(9,13)],W)
    poly([(9,24),(18,11),(26,24)],wall)
    line(9,22,18,10,W);line(18,10,26,22,W)
    box(1,23,34,24,W)
    for x in range(3,34,4):dot(x,25,[Y,R,M][(x+n)%3])
    oval(16,16,20,21,K);box(17,17,19,20,Y if lit else I)
    for x in [6,23]:
        box(x,28,x+6,36,K)
        box(x+1,29,x+5,35,Y if lit else I)
        line(x+3,29,x+3,35,O);line(x,32,x+6,32,O)
        line(x-1,37,x+7,37,W)
    box(14,29,20,42,K);box(15,30,19,41,R);dot(18,36,Y)
    box(13,42,21,43,I)
    if lit:
        # A wrapped box replaces the landing stripe. Hollow loops keep
        # the ribbon silhouette readable after NTSC color bleed.
        wrap,shade,bow=[(R,P,Y),(M,G,R),(V,P,C)][n]
        for x in (7,28):star(x,6,1,Y)
        box(12,5,23,11,wrap)
        box(22,6,23,11,shade)
        line(12,11,23,11,shade)
        box(11,4,24,5,wrap)
        line(12,6,23,6,shade)
        box(12,8,23,8,bow)
        box(17,4,18,11,bow)
        for x,sign in [(17,-1),(18,1)]:
            d.line([(x,3),(x+sign*3,0),(x+sign*4,0),
                    (x+sign*5,1),(x+sign*5,2),(x+sign*4,3),(x,3)],bow)
        box(17,2,18,3,bow)
        dot(17,2,W)
        line(12,4,14,4,W)
    else:
        for x in [10,17,24]:
            line(x-2,2,x,5,Y);line(x,5,x+2,2,Y)
        box(7,7,28,9,R)
        for x in range(7,29,4):line(x,7,x-2,9,W)
        line(7,10,28,10,Y)
    return im
def panel(a,b,c):
    canvas(128,44)
    d.rectangle((0,0,127,43),outline=C)
    d.rectangle((2,2,125,41),outline=B)
    label(None,6,a,Y,2,2);label(None,21,b,W);label(None,32,c,M)
    return im
def paste(pic,x,y):
    im.paste(pic,(x,y),pic.point(lambda i:255 if i!=T else 0))
def pack(pic,mask=False):
    pixels=list(pic.get_flattened_data() if hasattr(pic,'get_flattened_data') else pic.getdata())
    bits=[15 if i==T else 0 for i in pixels] if mask else [i&15 for i in pixels]
    return bytes(a*16+b for a,b in zip(bits[::2],bits[1::2]))
def runs(data):
    # Repeat packets and literals, 1..127 bytes each. Zero terminates.
    from itertools import groupby
    out=bytearray()
    literal=bytearray()
    def flush():
        if literal:
            out.append(len(literal))
            out.extend(literal)
            literal.clear()
    for value,group in groupby(data):
        n=len(list(group))
        if n<3:
            for _ in range(n):
                literal.append(value)
                if len(literal)==127:flush()
        else:
            flush()
            while n:
                m=min(n,127)
                out.extend([128+m,value])
                n-=m
    flush()
    return out+b'\x00'

def build():
    global im,d
    s0=sleigh(0);s1=sleigh(1);c=cane();g=gift()
    homes=[home(n,b) for b in [False,True] for n in range(3)]
    sky()
    box(0,0,159,19,K)
    label(3,2,"ENERGY",M);label(45,2,"MAGIC",H)
    label(86,2,"GIFTS",Y);label(122,2,"SCORE",C)
    for x in [2,44]:d.rectangle((x,9,x+35,16),outline=I)
    line(0,19,159,19,B)
    box(0,188,159,199,K)
    label(4,192,"TIME",C)
    label(32,192,":",W)
    label(48,192,"BEST",Y)
    label(94,192,"HOMES",C)
    label(136,192,"/1000",I)
    bg=im.copy()
    sky(True)
    for i,x in enumerate([1,41,81,121]):paste(homes[[3,1,5,0][i]],x,140)
    # Hand-cut, layered arcade lettering
    for y,t,col in [(10,'MIDNIGHT',C),(36,'EXPRESS',R)]:
        label((160-(sum(glyph(ch,True)[0]+1 for ch in t)-1)*4)//2+2,y+3,t,B,4,4)
        label(None,y,t,col,4,4)
        for j in range(y,y+20):
            for x in range(160):
                if im.getpixel((x,j))==col and (j==y or im.getpixel((x,j-1)) not in [col,Y,W]):
                    dot(x,j,W if col==C else Y)
    for x in [4,155]:star(x,23,2,Y);star(x,45,2,W)
    hero=s0.resize((72,44),Image.Resampling.NEAREST)
    paste(hero,42,61);paste(c,125,75);paste(g,25,82)
    box(9,108,150,137,K);line(9,108,150,108,C);line(9,137,150,137,C)
    label(None,112,"ARROWS FLY   SPACE FIRES",W)
    label(None,120,"FEED DEER   HIT STRIPED ROOFS",Y)
    label(None,128,"1000 HOMES    ENTER TO FLY",M)
    title=im.copy()
    Path('build/title.rle').write_bytes(runs(pack(title)))
    data=bytearray()
    def add(name,pic,masked=False):
        Path('build/'+name+'.bin').write_bytes(pack(pic)+(pack(pic,True) if masked else b''))
    add('title',title);add('sky',bg)
    for name,pic in zip(['s0','s1','cane','gift'],[s0,s1,c,g]):add(name,pic,True)
    for i,pic in enumerate(homes):
        assert pic.getbbox()[2]<=36
        add('h'+str(i),pic)
    for i,a,b in [(0,'OUT OF ENERGY','FLY THROUGH THE CANDY CANES'),
                  (1,'MAGIC LOST','LAND GIFTS ON STRIPED ROOFS'),
                  (2,'SUNRISE','THE TOWN WAKES UP TO CHRISTMAS'),
                  (3,'PERFECT NIGHT','1000 HOMES   ALL BELIEVE!'),
                  (4,'PAUSED','P TO RESUME')]:
        add('p'+str(i),panel(a,b,'ENTER RETRY   ESC EXIT' if i!=4 else 'ESC EXIT'))
    # Rising strip. Its left and right edges tile the sky in the DOS player.
    canvas(64,82)
    for y in range(82):
        color=[K,B,B,V,P,R,R,R,Y][y//10]
        if y%10 in (1,3) and y>=10:color=[K,B,B,V,P,R,R,R,Y][y//10-1]
        line(0,y,63,y,color)
    for r,c in [(27,R),(24,Y),(20,W)]:
        oval(32-r,41-r-4,32+r,41+r+4,c)
    for x,y in [(5,16),(53,9),(8,64),(57,59)]:star(x,y,1,Y)
    for x,y,w in [(7,49,20),(39,54,17),(16,59,24),(28,64,26)]:
        line(x,y,x+w,y,R)
    add('sun',im)
    for n in range(10):
        canvas(4,7)
        label(0,1,str(n),W)
        data+=pack(im)
    Path('build/digits.bin').write_bytes(data)
if __name__=='__main__':
    Path('build').mkdir(exist_ok=True)
    build()

