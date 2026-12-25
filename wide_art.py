"""Native RGBI assets for the 320-dot DOS renderers. All coordinates are pixels."""
from pathlib import Path
from random import Random
from PIL import Image, ImageDraw
from art import pack

K,B,G,C,P,V,O,A,S,I,M,L,R,H,Y,W,T = range(17)

# Five-column lettering, with one dot of side bearing.
FONT = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!.-/+:",
    ("0e11111f111111 1e11111e11111e 0f10101010100f 1e11111111111e "
     "1f10101e10101f 1f10101e101010 0f10101711110e 1111111f111111 "
     "0e04040404040e 0702020212120c 11121418141211 1010101010101f "
     "111b1515111111 11191513111111 0e11111111110e 1e11111e101010 "
     "0e11111115120d 1e11111e141211 0f10100e01011e 1f040404040404 "
     "1111111111110e 11111111110a04 1111111515150a 11110a040a1111 "
     "11110a04040404 1f01020408101f 0e11111111110e 040c040404040e "
     "0e11010204081f 1e01010e01011e 02060a121f0202 1f10101e01011e "
     "0e10101e11110e 1f010204080808 0e11110e11110e 0e11110f01010e "
     "04040404040004 00000000000606 0000001f000000 01010204081010 "
     "0004041f040400 00040400040400").split()))


class Tile:
    def __init__(self,w,h,bg=K):
        self.im=Image.new('L',(w,h),bg)
        self.d=ImageDraw.Draw(self.im)

    def line(self,c,*pts):
        self.d.line(pts,c)

    def rect(self,c,*pts):
        self.d.rectangle(pts,c)

    def poly(self,c,*pts):
        self.d.polygon(pts,c)

    def oval(self,c,*pts):
        self.d.ellipse(pts,c)

    def dot(self,c,x,y):
        self.d.point((x,y),c)

    def paste(self,other,x,y):
        pic=other.im
        self.im.paste(pic,(x,y),pic.point(lambda p: 0 if p==T else 255))

    def text(self,x,y,string,c,sx=1,sy=1):
        if x is None:x=(self.im.width-(6*len(string)-1)*sx)//2
        for char in string:
            for j,b in enumerate(bytes.fromhex(FONT.get(char,'00'*7))):
                for i in range(5):
                    if b & (16>>i):
                        color=c[j] if isinstance(c,tuple) else c
                        self.rect(color,x+i*sx,y+j*sy,x+(i+1)*sx-1,y+(j+1)*sy-1)
            x+=6*sx

    def star(self,x,y,c=Y):
        self.line(c,x-2,y,x+2,y)
        self.line(c,x,y-2,x,y+2)
        self.dot(W,x,y)

    def fir(self,x,y,h,lit=False):
        self.rect(O,x-1,y-4,x+1,y)
        for n in range(3):
            a=y-h+n*h//5
            b=a+h//2
            r=(n+3)*h//13
            self.poly(K,x,a,x-r,b,x+r,b)
            self.poly(G if lit else B,x,a+1,x-r+2,b-2,x,b-4,x+r-2,b-2)
            self.line(W if lit else I,x-r+1,b-1,x,a,x+2,a+3)
            self.line(L if lit else C,x-r+3,b-2,x-1,b-4)
            if lit:
                for j in range(-r+3,r-1,4):
                    self.dot([Y,R,L,H][(j//4+n)%4],x+j,b-3-abs(j)//4)
        if lit:self.star(x,y-h)

def landscape():
    t=Tile(320,200)
    rng=Random(24200)
    # Night sky, a halo around the moon, rolling layers of snow and rock.
    for y in range(55,139):
        for x in range(320):
            if (x+y)%2 and rng.randrange(76)<y-66:t.dot(B,x,y)
    for i in range(185):
        x,y=rng.randrange(320),rng.randrange(21,113)
        if i<9:t.star(x,y,I)
        else:t.dot(rng.choice([W,A,I,L]),x,y)
    for r,col in [(30,B),(26,I),(24,L),(22,W)]:
        t.oval(col,261-r,45-r*4//5,261+r,45+r*4//5)
    for x,y,r in [(246,44,3),(253,54,4),(268,34,3),(275,40,1),(261,57,2)]:
        t.oval(L,x-r,y-r//2,x+r,y+r//2)
        t.line(I,x-r,y,x-1,y+r//2)
    for x,y,r in [(8,91,64),(81,100,74),(205,88,75),(281,82,84),(123,72,91)]:
        t.poly(B,x-r,139,x,y,x+r,139)
        t.poly(I,x-r,138,x,y,x-14,y+26,x-23,y+30,x-30,134)
        t.poly(C,x,y,x+r,139,x+32,128,x+14,y+29,x+12,y+32)
        t.poly(L,x-29,y+22,x,y,x+27,y+18,x+12,y+12,x+14,y+19,x+2,y+8,x-3,y+18,x-6,y+13)
        t.line(W,x-34,y+25,x,y,x+12,y+8)
        for j in range(7):
            xx=x+rng.randrange(-32,36)
            yy=y+27+rng.randrange(17)
            t.line(B,xx,yy,xx+(8 if xx>x else -9),yy+8)
    for i in range(56):
        x,y=rng.randrange(-5,320),rng.randrange(118,135)
        t.rect(K,x,y,x+11,139)
        t.poly(K,x-1,y,x+5,y-5,x+12,y)
        for j in range(3):
            t.dot(rng.choice([O,Y,R]),x+j*3+2,y+2)
    t.rect(K,181,106,197,137)
    t.poly(K,178,109,189,90,200,109)
    t.line(W,178,109,189,90,199,108)
    t.line(Y,189,86,189,94)
    t.line(Y,186,89,192,89)
    t.oval(Y,185,107,193,114)
    t.line(O,189,108,189,111,191,111)
    for x in (2,12,28,49,76,85,118,139,158,170,204,219,227,247,271,299,312):
        t.fir(x,140,rng.randrange(19,37),x in (28,85,158,219,299))
    t.rect(K,0,138,319,183)
    t.rect(I,0,184,319,189)
    t.rect(W,0,184,319,185)
    for i in range(58):
        x,y=rng.randrange(320),rng.randrange(186,190)
        t.line(rng.choice([L,B,W]),x,y,x+rng.randrange(3,13),y)
    for x,s,c in [(8,'ENERGY',M),(92,'MAGIC',H),(174,'GIFTS',Y),(244,'SCORE',L)]:
        t.text(x,1,s,c)
    for x in [8,92]:
        t.d.rectangle((x-2,9,x+65,16),outline=I)
        t.line(L,x-1,9,x+38,9)
    t.line(B,0,18,319,18)
    t.text(6,191,'TIME',L)
    t.text(65,191,':',W)
    t.text(96,191,'BEST',Y)
    t.text(192,191,'HOMES',L)
    t.text(272,191,'/1000',L)
    return t


def sleigh(f):
    t=Tile(72,22,T)
    # Curved runners, upholstered seat, Santa and the sack of toys.
    t.line(O,2,20,26,20,31,18,33,16)
    t.line(Y,0,19,25,19,31,17,32,15,34,15)
    for x in (6,23):t.line(Y,x,16,x+2,19)
    t.oval(O,0,6,14,15)
    t.line(Y,2,11,3,8,7,7)
    t.poly(O,5,6,3,3,8,4,11,3,9,7)
    t.line(R,5,6,10,6)
    t.oval(P,10,6,23,15)
    t.oval(R,13,6,23,14)
    t.rect(W,18,8,19,12)
    t.oval(W,12,2,23,10)
    t.rect(Y,17,4,22,6)
    t.dot(K,20,5)
    t.dot(R,23,6)
    t.line(A,15,7,17,10,20,10)
    t.poly(R,9,3,13,0,20,0,22,2,15,2)
    t.line(W,14,3,22,3)
    t.oval(W,8,3,10,5)
    t.line(R,20,9,25,10,28,8)
    t.rect(M,27,7,29,9)
    t.poly(P,0,10,9,13,23,13,32,11,29,16,23,17,5,17)
    t.line(R,2,12,10,15,24,15,30,13)
    t.line(Y,0,10,10,13,23,13,32,11,32,10,30,10)
    t.line(Y,5,17,25,17)
    t.line(W,13,15,17,15)
    t.dot(W,15,14)
    t.line(Y,29,9,36,12,43,12,59,8+f)
    t.line(O,29,10,36,14,45,14,59,10+f)
    # Bent knees, split hooves and antlers change pose in the two frames.
    for j,(x,knee,end) in enumerate([(45,-3,-5),(48,1,3),(55,-2,0),(57,3,5)]):
        if f:knee,end=[(-4,-7),(-2,-5),(4,7),(3,8)][j]
        t.line(O,x,12+f,x+knee,15+f,x+end,19-2*f)
        t.line(A,x+end,19-2*f,x+end+1,19-2*f)
    t.oval(O,42,8+f,58,14+f)
    t.line(W,43,10+f,39,7+f,41,10+f)
    t.line(Y,45,9+f,51,9+f)
    t.poly(O,53,11+f,59,4+f,64,5+f,59,13+f)
    t.line(W,61,8+f,59,12+f,56,14+f)
    t.line(R,55,8+f,61,10+f)
    t.rect(Y,58,10+f,59,11+f)
    for x in (59,64):
        t.line(Y,x,5+f,x-4,2+f,x-4,f)
        t.line(Y,x-3,3+f,x-6,3+f,x-7,2+f)
        t.line(Y,x-1,3+f,x-1,1+f)
    t.oval(O,58,4+f,66,8+f)
    t.oval(Y,64,6+f,69,8+f)
    t.rect(W,62,5+f,64,6+f)
    t.dot(K,63,5+f)
    t.oval(R,68,4+f,71,7+f)
    t.dot(W,69,5+f)
    return t


def candy():
    t=Tile(20,16,T)
    for x,c in enumerate([P,R,W,W,W,A],2):
        t.line(c,x,15,x,4,x+3,1,x+7,1,x+10,4,x+10,7)
    for y in (6,10,14):
        t.line(R,3,y,6,y-3)
        t.line(R,3,y+1,6,y-2)
    t.line(R,8,1,9,3)
    t.line(R,12,6,16,4)
    t.star(15,12)
    return t


def parcel():
    t=Tile(16,10,T)
    t.rect(P,2,4,13,9)
    t.rect(R,2,4,11,8)
    t.rect(M,1,3,14,4)
    t.rect(Y,7,2,8,9)
    t.line(Y,7,2,3,0,2,1,3,2,12,2,13,1,12,0,8,2)
    t.dot(W,7,1)
    return t

def cottage(n,lit):
    t=Tile(84,44)
    wall,roof,trim=[(P,R,Y),(B,V,H),(G,C,L)][n]
    t.rect(wall,8,21,63,42)
    t.rect(S,9,40,62,42)
    for yy in (27,31,35,39):
        t.line(K,9,yy,62,yy)
        for j in range(11,62,10):t.dot(S,j+yy%3,yy-1)
    t.rect(P,53,9,59,18)
    t.rect(W,52,8,60,9)
    t.line(R,54,11,58,11)
    t.line(R,54,13,58,13)
    t.poly(roof,2,23,16,10,53,10,69,23)
    for j in range(3):
        y=14+3*j
        t.line(wall,14-j*3,y,54+j*3,y)
        for x in range(16-j*3,55+j*3,6):t.dot(trim,x,y-1)
    t.poly(W,12,13,17,10,53,10,57,13,44,12,40,14,28,12,23,14)
    t.rect(W,2,22,69,23)
    t.line(I,4,24,67,24)
    for x in range(4,69,4):
        t.line(L,x,23,x,24+x%3)
        t.dot([Y,R,M,H][(x//4+n)%4],x+1,25)
    t.poly(wall,18,23,35,10,53,23)
    t.line(I,17,23,35,10,54,23)
    t.line(W,17,22,35,9,54,22)
    t.oval(K,30,14,40,22)
    glass=Y if lit else I
    t.oval(glass,31,15,39,21)
    t.line(O,35,15,35,21)
    t.line(O,31,18,39,18)
    for x in (12,46):
        t.rect(K,x,27,x+12,37)
        t.rect(glass,x+1,28,x+11,36)
        t.line(W if lit else L,x+1,28,x+10,28)
        t.line(O,x+6,28,x+6,36)
        t.line(O,x,32,x+12,32)
        t.line(W,x-1,37,x+13,37)
        t.line(L,x,38,x+10,38)
    t.rect(K,28,27,41,42)
    t.rect(R,30,28,39,41)
    t.rect(P,31,29,38,41)
    t.oval(G,32,30,37,34)
    t.dot(Y,34,30)
    t.dot(Y,38,36)
    t.rect(I,26,42,43,43)
    t.line(W,27,42,42,42)
    if lit:
        wrap,shade,bow=[(R,P,Y),(M,G,R),(H,V,L)][n]
        t.star(14,6)
        t.star(57,6)
        t.rect(shade,24,4,47,11)
        t.rect(wrap,24,6,44,10)
        t.rect(wrap,22,4,49,5)
        t.line(bow,24,8,47,8)
        t.rect(bow,34,3,37,11)
        t.line(bow,35,3,29,0,26,0,25,2,27,3,44,3,46,2,45,0,42,0,36,3)
        t.dot(W,35,3)
        t.line(W,23,4,28,4)
    else:
        for x in (20,35,50):
            t.line(Y,x-4,2,x,5,x+4,2)
            t.dot(W,x,4)
        t.rect(R,14,7,57,9)
        for x in range(17,58,6):
            t.line(W,x,7,x-2,9)
            t.line(W,x+1,7,x-1,9)
        t.line(Y,14,10,57,10)
    assert t.im.getbbox()[2]<=72
    return t


def intro(scene,homes):
    t=Tile(320,200)
    t.paste(scene,0,0)
    t.rect(K,0,0,319,67)
    t.rect(K,220,67,319,70)
    t.rect(I,0,188,319,199)
    t.line(L,0,189,319,189)
    t.line(W,0,193,319,193)
    for i,x in enumerate((2,82,162,242)):
        t.paste(homes[(3,1,5,0)[i]],x,140)
    for y,s,col in [(2,'MIDNIGHT',(W,L,L,L,I,I,I)),(33,'EXPRESS',(W,Y,Y,R,R,R,P))]:
        x=(320-(6*len(s)-1)*5)//2
        for shift in (4,3,2,1):
            t.text(x+shift,y+shift,s,B,5,4)
        t.text(x,y,s,col,5,4)
    for x,y in ((18,12),(39,48),(290,21),(267,55),(120,76),(25,86),(304,76)):
        t.star(x,y,L if y%2 else Y)
    # A separate 153-dot title illustration. The rider and harness sit
    # above the mountain ridge, with an open silhouette around the legs.
    for y in range(68,108):
        margin=(y-68)//2
        t.line(K,84-margin,y,221+margin,y)
    rng=Random(320)
    for _ in range(128):
        x,y=rng.randrange(63,244),rng.randrange(68,108)
        if rng.randrange(44)<max(y-91,abs(x-153)-68):
            t.dot(B,x,y)
    for x,y in [(82,78),(94,68),(147,72),(159,94),(175,76),(193,68),(228,88)]:
        t.dot(I,x,y)
    # Brass runners and the shadow under the seat
    t.line(O,80,104,127,104,139,101,143,97)
    t.line(Y,78,103,127,103,139,100,144,96,144,94,141,94)
    t.line(W,81,103,104,103)
    t.line(Y,91,97,95,103)
    t.line(Y,124,98,127,103)
    t.oval(O,81,78,108,96)
    t.poly(O,91,79,87,73,95,75,103,73,100,81)
    t.line(Y,84,87,87,82,91,80)
    t.line(R,90,78,101,78)
    t.oval(P,99,79,129,96)
    t.oval(R,105,78,127,96)
    t.rect(W,120,83,122,94)
    t.line(A,119,86,117,93)
    # Fur, cheek and moustache
    t.oval(W,102,71,124,88)
    t.oval(Y,111,71,125,81)
    t.oval(R,123,77,127,79)
    t.line(O,113,75,116,74)
    t.line(K,119,75,121,75,121,76)
    t.oval(R,112,77,115,78)
    t.line(A,106,82,111,87,115,87)
    t.poly(W,120,78,128,82,124,82,122,81,119,84,114,83)
    t.line(A,116,82,120,79,125,81)
    t.line(P,120,83,122,83)
    t.poly(R,97,73,102,68,112,65,119,66,125,72,107,72)
    t.line(P,100,71,109,69,107,72)
    t.line(Y,112,66,119,67)
    t.rect(W,105,71,125,73)
    t.oval(W,94,71,99,75)
    t.line(A,106,73,112,73)
    t.poly(P,111,85,122,89,133,84,134,89,123,93,111,89)
    t.line(R,112,85,122,88,132,84)
    t.line(W,127,86,130,90)
    t.oval(G,130,81,137,87)
    t.line(M,131,83,134,81,137,82)
    t.poly(P,79,86,92,90,105,92,130,92,144,88,138,96,127,100,95,100,84,96)
    t.line(R,81,88,96,94,128,94,141,90)
    t.line(R,90,95,99,98,127,98,137,95)
    t.line(Y,79,86,95,91,128,91,145,87,146,85,143,85)
    t.line(Y,87,96,96,99,128,99,138,96)
    t.star(111,95)
    for x in (99,103,119,123):t.dot(Y,x,95)
    # Reindeer in mid-stride
    for j,(x,k,h) in enumerate([(166,160,151),(171,172,166),(186,193,194),(190,199,208)]):
        t.line(O,x,89,k,96,h,100)
        t.line(O,x+1,89,k+1,96,h,101)
        t.line(A,h-1,101,h+2,101)
    t.oval(O,160,80,192,92)
    t.poly(O,183,84,195,72,205,74,196,88,187,92)
    t.poly(W,162,86,155,80,155,78,162,81,165,83)
    t.line(Y,167,82,177,81,183,82)
    t.line(A,171,91,182,91,188,89)
    t.line(W,197,80,195,86,192,89)
    t.line(R,189,77,200,83)
    t.line(P,190,79,197,83)
    t.oval(Y,192,83,196,86)
    for x,y in [(198,73),(206,72)]:
        t.line(Y,x,y,x-5,69,x-5,66)
        t.line(Y,x-2,71,x-8,71,x-10,68)
        t.line(Y,x-1,70,x-1,67)
    t.poly(O,198,73,189,72,193,76,199,76)
    t.oval(O,195,72,212,80)
    t.oval(Y,207,76,218,81)
    t.oval(W,201,73,206,77)
    t.rect(K,204,74,205,76)
    t.line(O,209,79,213,79,214,78)
    t.oval(R,215,73,222,78)
    t.line(W,217,74,219,74)
    t.line(O,137,85,152,91,171,90,192,82)
    t.line(Y,137,84,151,88,171,87,192,81)
    for x,y in [(148,87),(158,88),(167,87),(178,85)]:
        t.dot(W,x,y)
    t.paste(candy(),247,77)
    t.paste(parcel(),51,85)
    t.rect(K,25,108,294,138)
    t.d.rectangle((25,108,294,138),outline=I)
    t.text(None,111,'ARROWS FLY    SPACE FIRES',W)
    t.text(None,120,'FEED DEER    HIT STRIPED ROOFS',Y)
    t.text(None,129,'1000 HOMES    ENTER TO FLY',M)
    return t


def panel(a,b,c):
    t=Tile(256,44)
    t.d.rectangle((0,0,255,43),outline=L)
    t.d.rectangle((3,2,252,41),outline=B)
    for x in (13,242):t.star(x,11)
    t.text(None,5,a,Y,2,2)
    t.text(None,22,b,W)
    t.text(None,32,c,M)
    return t


def dawn():
    t=Tile(128,82)
    for y in range(82):
        i=y//10-int(y>10 and y%10 in (1,3))
        t.line([K,B,I,V,H,R,R,Y,Y][i],0,y,127,y)
    for r,c in [(54,R),(47,Y),(40,W)]:
        h=round(r*.81)
        t.oval(c,64-r,40-h,64+r,40+h)
    for x,y in ((10,16),(106,9),(16,64),(113,59)):t.star(x,y)
    for x,y,w in [(14,49,40),(78,54,34),(32,59,48),(56,64,52)]:
        t.line(R,x,y,x+w,y)
    return t


def build():
    dest=Path('build')
    scene=landscape()
    homes=[cottage(i,lit) for lit in (False,True) for i in range(3)]
    (dest/'TITLE.320').write_bytes(pack(intro(scene,homes).im))
    (dest/'SKY.320').write_bytes(pack(scene.im))
    bank=bytearray()
    symbols=[]
    def add(name,t,mask=False):
        symbols.append(f'%define W_{name} {len(bank)}')
        bank.extend(pack(t.im))
        if mask:bank.extend(pack(t.im,True))
    for name,t in [('S0',sleigh(0)),('S1',sleigh(1)),('GIFT',parcel()),('CANE',candy())]:
        add(name,t,True)
    for i in range(10):
        t=Tile(8,7)
        t.text(1,0,str(i),W)
        add('D'+str(i),t)
    for i,t in enumerate(homes):add('H'+str(i),t)
    for i,(a,b) in enumerate([('OUT OF ENERGY','FLY THROUGH THE CANDY CANES'),
                              ('MAGIC LOST','LAND GIFTS ON STRIPED ROOFS'),
                              ('SUNRISE','THE TOWN WAKES UP TO CHRISTMAS'),
                              ('PERFECT NIGHT','1000 HOMES   ALL BELIEVE!'),
                              ('PAUSED','P TO RESUME')]):
        if i==4:add('SUN',dawn())
        add('P'+str(i),panel(a,b,'ENTER RETRY    ESC EXIT' if i!=4 else 'ESC EXIT'))
    assert len(bank)<65535
    symbols.append(f'%define W_BYTES {len(bank)}')
    (dest/'ART.320').write_bytes(bank)
    (dest/'wide.inc').write_text('\n'.join(symbols)+'\n')

