"""Seeded survival model. One aim decision per visible roof, discrete game physics."""
from random import Random
from statistics import mean, median
from collections import Counter
import sys

RAMP = 2400
BASE = 2600
KNEE = 2700
HOMES = 1000
LAST_CENTER = 45 + 38*(HOMES-1)
FINISH = LAST_CENTER + 12
HEIGHTS = (48,91,30,74,46,105,59,24,84,41,98,63,34,102,52,29,77)

def speed(n):
    return RAMP+min(n,3600)+min(1199,max(0,n-3600)//16)

def cost(n):
    return BASE + n//2 + n*n//4096 + max(0,n-KNEE)**2//192

def distance(n):
    slow=max(0,n-3600)
    m=n-slow
    q,r=divmod(slow,16)
    return n+(m*(m+1)//2+3600*slow+8*q*(q-1)+q*(r+1))//RAMP

def fall(y):
    age=0
    bottom=y+17
    while bottom<138:
        age+=1
        bottom+=4+age//4
    return age

def trial(seed, sigma, lapse, reaction, table, exact=False, skip=None):
    # Fly at x=10, tracking each visible cane after a delay. Aim one throw
    # per house, subject to Gaussian error in the timing of the release.
    rand=Random(seed)
    hits=misses=caught=skips=0
    energy=magic=32
    y=63
    cx=63
    ci=0
    steering=reaction
    aim=rand.gauss(0,sigma)
    target=45
    ready=0
    airborne=[]
    delivered=set()
    for n,(pos,step,fuel,drain,velocity) in enumerate(table,1):
        cy=HEIGHTS[ci]
        if cx<=75:
            if steering>0:
                steering-=1
            elif steering==0:
                if y+4<cy: y+=3
                elif y>cy+4: y-=3
        cx-=step
        if 6<=cx<=27 and -14<=cy-y<=20:
            energy=min(32,energy+22)
            caught+=1
            cx=-1
        elif cx<0:
            skips+=1
        if cx<0:
            cx=92
            ci=ci%16+1
            steering=-1 if rand.random()<lapse else reaction
        energy-=fuel
        magic-=drain
        if energy<=0 or magic<=0:break
        for landing,center in airborne[:]:
            if landing != n:
                continue
            airborne.remove((landing,center))
            ordinal=(center-45+19)//38
            if (0<=ordinal<HOMES and ordinal not in delivered
                    and abs(center-45-38*ordinal)<=5):
                magic=min(32,magic+15)
                delivered.add(ordinal)
                hits+=1
            else:
                magic-=3
                misses+=1
                if magic<=0:break
        if magic<=0:break
        if pos>=FINISH:
            return n/20, 'perfect' if hits==HOMES else 'sunrise',hits,misses,caught,skips
        if target>LAST_CENTER or n<ready or len(airborne)>=3:
            continue
        age=FALL[y]
        xx=16+(age+1)//2
        # Estimate the lead from current speed. The perfect controller can
        # also account for every future fractional scroll step.
        center=distance(n+age)+xx
        fire=(target-center<=3 if exact else
              target-pos<=xx+velocity*age+(velocity+.5)*aim)
        if target-pos<=88 and fire:
            if target!=skip:
                airborne.append((n+age,center))
                ready=n+6
            target+=38
            aim=rand.gauss(0,sigma)
    assert energy<=0 or magic<=0
    return n/20, 'energy' if energy<=0 else 'magic',hits,misses,caught,skips

FALL=[fall(y) for y in range(130)]
def timeline():
    fuel=magic=0
    n=0
    while distance(n)<FINISH:
        n+=1
        v=speed(n)
        raw=cost(n)
        f,fuel=divmod(fuel+min(raw,v*3//2),16384)
        m,magic=divmod(magic+min(raw,v*5//2),16384)
        yield distance(n),distance(n)-distance(n-1),f,m,v/RAMP

def report(samples=200):
    table=list(timeline())
    assert max(row[1] for row in table)==3
    assert sum(row[1] for row in table)==sum(speed(i) for i in range(1,len(table)+1))//RAMP
    # Bounds on sustained costs. A house every 38 bytes, and candy going
    # from 92 to at least 0, including up to two bytes of step overshoot.
    assert 38*6000 < 15*16384
    assert 94*3600 < 22*16384
    for omit,count,end in [(None,1000,'perfect'),(45+9*38,999,'sunrise')]:
        result=trial(0,0,0,0,table,True,omit)
        print('exact',result)
        assert result[1:3]==(end,count) and result[5]==0
    for name,sigma,lapse,reaction in [('average',3.0,.12,6),('strong',1.0,.015,3)]:
        rows=[trial(seed,sigma,lapse,reaction,table) for seed in range(samples if sigma else 1)]
        t,why,h,m,c,s=zip(*rows)
        print(name,'mean/median/p10/p90',round(mean(t),1),median(t),sorted(t)[len(t)//10],sorted(t)[len(t)*9//10],
            'deliveries %.1f%% canes %.1f%%'%(100*sum(h)/(sum(h)+sum(m)),100*sum(c)/(sum(c)+sum(s))),Counter(why))
if __name__=='__main__':report(int(sys.argv[1]) if len(sys.argv)>1 else 500)
