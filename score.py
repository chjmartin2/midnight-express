"""Compile the user's slayride.mid to four 60 Hz DOS streams. Python 3, no dependencies."""
from collections import defaultdict,Counter,deque
from pathlib import Path
from struct import pack,unpack_from
from hashlib import sha256
import sys,math
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'build'
RATE=1193182/19886

def read_song(path):
    d=path.read_bytes()
    assert sha256(d).hexdigest()=='f0dc972e0405e6632e9ba18d4eeb6fecd8dfe4d43c5df4a27f35307123059836', 'Use the 43,089-byte slayride.mid from the XMAS folder.'
    assert d[:4]==b'MThd' and unpack_from('>H',d,8)[0]==1
    count,ppq=unpack_from('>HH',d,10)
    pos=14
    events=[]
    def var():
        nonlocal pos
        v=0
        while True:
            b=d[pos];pos+=1
            v=v*128+(b&127)
            if b<128:return v
    for track in range(count):
        assert d[pos:pos+4]==b'MTrk'
        end=pos+8+unpack_from('>I',d,pos+4)[0];pos+=8
        t=0
        while pos<end:
            t+=var()
            if d[pos]&128:status=d[pos];pos+=1
            if status>=240:
                kind=None
                if status==255:kind=d[pos];pos+=1
                ln=var()
                if kind==81:events.append((t,0,int.from_bytes(d[pos:pos+ln],'big'),0))
                if kind==47:events.append((t,1,0,0))
                pos+=ln
            else:
                n=1 if status>>4 in (12,13) else 2
                events.append((t,status,d[pos],d[pos+1] if n==2 else 0))
                pos+=n
        assert pos==end
    tempo=500000;last=tm=0;notes=[];held=defaultdict(deque);ctrl=[]
    for t,status,k,v in sorted(events,key=lambda z:z[0]):
        tm+=(t-last)*tempo;last=t
        tick=round(tm*RATE/(ppq*1e6))
        if status==0:tempo=k;continue
        ch=(status&15)+1;op=status>>4
        if op==9 and v:held[ch,k].append((tick,v))
        elif op in (8,9) and held[ch,k]:
            st,vel=held[ch,k].popleft()
            notes.append((st,max(st+1,tick),ch,k,vel))
        elif op==14 or (op==11 and k in (1,11) and tick>60):
            ctrl.append((tick,status,k,v))
    assert not any(held.values()) and len(notes)==5005,'Expected the full slayride.mid arrangement'
    return sorted(notes),tick,ctrl

def packets(name,seq,width):
    times=sorted(set([0]+[t for t,b in seq.items() if b]))
    data=bytearray();peak=0
    for t,end in zip(times,times[1:]+[N]):
        b=bytes(seq.get(t,[]))
        assert len(b)%width==0
        peak=max(peak,len(b)//width)
        assert end>t
        while end>t:
            dt=min(255,end-t)
            data+=bytes([dt,len(b)//width])+b
            t+=dt;b=b''
    assert len(data)<65536
    (OUT/name).write_bytes(data)
    print(name,len(data),'bytes, max payload',peak)
def mt32():
    # Original 8 parts -> default MT-32 parts 1..8 on wire channels 2..9.
    programs=[4,64,9,48,95,51,79,101]
    volume=[74,93,80,72,90,76,86,78,82]
    q=defaultdict(list)
    for i,vol in enumerate(volume,1):
        if i<9:q[i*2].append([0xc0+i,programs[i-1]])
        q[i*2+1].append([0xb0+i,7,vol])
        q[i*2+1].append([0xb0+i,10,64])
    for t,h,k,v in controls:
        c=h&15
        if c<8:q[t].append([h+1,k,v])
    for t,u,c,k,v in notes:
        if c==10:
            c=9
            k={83:70,40:38}.get(k,k)
            if k in (56,68,70,51):v=round(v*.70)
        q[u].append([0x80+c,k,0])
        q[t].append([0x90+c,k,v])
    for c in range(1,10):q[N-18+c].append([0xb0+c,123,0])
    seq=defaultdict(list);latency=0
    for t,items in sorted(q.items()):
        for b in sorted(items,key=lambda m:m[0]>>4==9):
            u=t
            while len(seq[u])+len(b)>18:u+=1
            seq[u].extend(b);latency=max(latency,u-t)
    packets('NIGHT.MT',seq,1)
    print('UART max spill',latency,'ticks')
    # Standalone MIDI with the same scheduled packets, 120 BPM at 30 PPQ.
    def vlq(v):
        b=[v&127];v>>=7
        while v:b.insert(0,128|(v&127));v>>=7
        return bytes(b)
    data=bytearray(b'\x00\xff\x51\x03\x07\xa1\x20');prev=0
    for t,b in sorted(seq.items()):
        i=0
        while i<len(b):
            n=2 if b[i]>>4==12 else 3
            data+=vlq(t-prev)+bytes(b[i:i+n]);prev=t;i+=n
    data+=vlq(N-prev)+b'\xff\x2f\x00'
    (OUT/'Sleigh-Ride-MT32.mid').write_bytes(b'MThd'+pack('>IHHH',6,0,1,30)+b'MTrk'+pack('>I',len(data))+data)

def hz(k):return 440*2**((k-69)/12)
def top(a):
    return max(a,key=lambda n:(n[3],n[0]),default=None)
def tandy_parts(notes, length):
    """One phrase at a time. Boundaries are source MIDI attacks in 60 Hz ticks.
    The upper note of a chord is selected once. Never fall through to a lower
    harmony when it releases, or let a backing instrument fill a lead rest.
    """
    sections = [
        # first tick, MIDI channel (1-based), octave offset in semitones
        (0,8,0), (1084,5,12), (1800,3,0), (2961,5,12),
        (3813,3,0), (4974,5,12), (5826,4,0), (6987,5,12),
        (7839,3,0), (9000,5,12), (9755,8,0), (9852,5,12)]
    lead = {}
    bass = {}
    for t,u,ch,key,vel in notes:
        if ch==2:
            # One fixed transposition keeps the walking line continuous across
            # the 10-bit PSG cutoff instead of folding individual notes.
            bass[t]=(key+24,u,vel,False)
        else:
            _,part,shift=next(s for s in reversed(sections) if t>=s[0])
            if ch!=part:continue
            if t in lead and lead[t][0]>=key+shift:continue
            lead[t]=(key+shift,u,vel,ch==8)
    for lane,events in enumerate((lead,bass)):
        times=sorted(events)
        for t,nxt in zip(times,times[1:]+[length]):
            key,end,velocity,bell=events[t]
            # Allow a brief falling envelope on the original short bell hits.
            # Leave a one-tick separation before the next attack where possible.
            if bell:end=max(end,t+12)
            stop=min(end,nxt-(nxt-t>=5))
            if stop<=t:continue
            yield lane,t,stop,key,velocity,bell

def tandy_support(notes,length):
    """Thin the existing piano chords and drum track without filling melody rests."""
    voices = [[None]*length for _ in range(2)]
    for lane,t,end,key,_,_ in tandy_parts(notes,length):
        voices[lane][t:end]=[key]*(end-t)
    lead,bass=voices
    piano=defaultdict(list)
    drums={}
    for t,u,c,k,v in notes:
        if c==1:
            piano[t].append((k,u))
        if c==10:
            # Keep the opening ride and shaker break, then only kick and snare.
            if (t<465 and k==51) or (465<=t<1058 and k==83) or k in (35,40):
                drums[t]=k

    last=-40
    for t,chord in sorted(piano.items()):
        if t-last<36 or not lead[t] or not bass[t]:continue
        # A short inner chord tone under a stable lead, never a second tune.
        end=t
        while end<min(length,t+11) and lead[end]==lead[t] and bass[end]==bass[t]:
            end+=1
        if end-t<5:continue
        choices=[p for k,u in chord for p in (k,k+12) if u>=end
                 and (lead[t]-p) in (3,4,5,7,8,9)
                 and (p-bass[t]) in (3,4,5,7,8,9,15,16)]
        if choices:
            pitch=min(choices,key=lambda p:abs(lead[t]-p-5))
            yield 2,t,end,pitch
            last=t

    last=-20
    for t,k in sorted(drums.items()):
        if t-last<15:continue
        # Drop syncopated kick doubles. Fixed white noise leaves tone 3 free.
        if k==35 and t not in piano:continue
        yield 3,t,t+3,0xe6 if k==35 else 0xe5 if k==40 else 0xe4
        last=t

def psg_period(key):
    return round(3579545/(32*hz(key)))

def tandy_voicing(notes,length):
    """Edit only Tandy backing parts. Keep the same melody, accents and pulse."""
    parts=list(tandy_parts(notes,length))
    support=list(tandy_support(notes,length))
    lead,inner=[0]*length,[0]*length
    for lane,t,u,k,*_ in parts+support:
        if lane==0:lead[t:u]=[k]*(u-t)
        if lane==2:inner[t:u]=[k]*(u-t)
    piano=defaultdict(set)
    for t,u,ch,k,_ in notes:
        if ch==1:piano[t].update((k,k-12))

    for lane,t,u,k,v,bell in parts:
        if lane:
            # A chromatic approach can rub against a held melody, or turn
            # a major chord into an augmented triad in the reduced voicing.
            clashes=[i for i in range(t,u) if lead[i] and
                     ((lead[i]-k)%12 in (1,11) or
                      (inner[i] and (lead[i]-inner[i])%12==(inner[i]-k)%12==8))]
            if clashes:
                if clashes[0]>=u-3:
                    # Release just before an overlapping pickup.
                    u=clashes[0]
                else:
                    # Select the closest concurrent piano pitch in bass range.
                    k=min(piano[t],key=lambda p:(abs(p-k),p))
        yield lane,t,u,k,v,bell,backing_period(k,lead[t:u]) if lane else psg_period(k)
    for lane,t,u,k in support:
        # The white-noise control is independent of the tone dividers.
        period=backing_period(k,lead[t:u]) if lane==2 else None
        yield lane,t,u,k,None,False,period

def backing_period(key,melody):
    """Lock sustained octaves and tighten fifths, once per note, within 5 cents."""
    nominal=psg_period(key)
    targets=[]
    for high,count in Counter(melody).items():
        if not high or count<5:continue
        octaves,interval=divmod(high-key,12)
        if interval in (0,7):
            ratio=(1 if interval==0 else 1.5)*2**octaves
            targets.append((count,psg_period(high)*ratio))
    if not targets:return nominal
    ideal=3579545/(32*hz(key))
    choices=[p for p in range(nominal-1,nominal+2) if abs(1200*math.log2(p/ideal))<=5]
    if not choices:return nominal
    return min(choices,key=lambda p:(sum(n*(p-goal)**2 for n,goal in targets),abs(p-ideal)))

def tandy():
    seq=defaultdict(list)
    seq[0]=[0x9f,0xbf,0xdf,0xff]
    for lane,t,end,key,v,bell,period in tandy_voicing(notes,N):
        if lane==3:
            seq[t].extend([key,0xfa if key==0xe4 else 0xf9])
            seq[t+1].append(0xfd)
            seq[end].append(0xff)
            continue
        assert 1<=period<=1023
        latch=0x80+lane*32
        vol=latch+16
        seq[t].extend([latch+(period&15),period>>4])
        if lane==2:
            seq[t].append(0xd9)
            seq[t+3].append(0xdb)
            if t+7<end:seq[t+7].append(0xdd)
            seq[end].append(0xdf)
            continue
        # Keep the lead and bass levels and articulation from the duet.
        base=(4 if lane==0 else 7)+min(2,(127-v)//24)
        envelope=((0,0),(2,2),(5,5),(9,8)) if bell else (
            ((0,0),(4,2),(11,4),(24,6)) if lane else ((0,0),(5,1),(16,2)))
        for dt,drop in envelope:
            if t+dt<end:
                seq[t+dt].append(vol+min(14,base+drop))
        seq[end].append(vol+15)
    packets('NIGHT.PSG',seq,1)

def speaker_words(notes, length):
    """One PIT setting per game tick. No counterline or drum simulation."""
    words=[0]*length
    for lane,start,stop,key,_,_ in tandy_parts(notes,length):
        if lane:
            # The opening tune passes to a solo instrument on channel 2.
            # Keep just this continuation in the same register as the bells.
            if not 310 < start < 699:continue
            key+=12
            stop=min(stop,start+42)  # release the long pickup before it drones
        elif start==310:
            # This note doubles the handoff. Avoid a second attack.
            stop=min(stop,329)
        # One octave below the PSG melody for a gentler square-wave lead.
        div=round(1193182/hz(key-12))
        assert 0<div<65536 and all(x==0 for x in words[start:stop])
        words[start:stop]=[div]*(stop-start)
    return words

def compile_chips():
    fm=defaultdict(list)
    # OPL2 two-operator patch settings, in modulator/carrier column order.
    patches=[
     (0x21,0x21,0x20,0x08,0xb4,0xe3,0x45,0x36,6), # brass
     (0x21,0x01,0x19,0x06,0xf4,0xf4,0x75,0x68,4), # plucked bass
     (0x01,0x01,0x23,0x11,0xf5,0xf5,0x84,0x67,2),
     (0x03,0x01,0x26,0x13,0xf6,0xf5,0x85,0x68,2),
     (0x21,0x21,0x22,0x10,0xa3,0xb3,0x55,0x46,4),
     (0x06,0x01,0x27,0x10,0xf7,0xf5,0xa5,0x77,2)]
    def reg(t,r,v):fm[t].extend([r,v])
    for c,patch in enumerate(patches):
        off=(0,1,2,8,9,10)[c]
        for j,x in enumerate(patch[:8]):reg(c*2,(0x20,0x40,0x60,0x80)[j//2]+off+3*(j%2),x)
        reg(c*2,0xc0+c,patch[-1])
    reg(13,0xbd,0x20)
    prevfm=[None]*6
    rhythm=0;pool=[]
    starts=defaultdict(list)
    for n in notes:starts[n[0]].append(n)
    for t in range(N):
        pool=[z for z in pool if z[1]>t]+starts[t]
        part=defaultdict(list)
        for n in pool:part[n[2]].append(n)
        drums={n[3] for n in starts[t] if n[2]==10}
        keys=sorted(part[1],key=lambda z:z[3])
        bass=top(part[2]);brass=top(part[5]);glock=top(part[8])
        # AdLib channels 6..8 stay in rhythm mode so the game can trigger effects.
        choices=[brass or top(part[7]),bass,keys[0] if keys else None,
                 keys[-1] if len(keys)>1 else None,top(part[3]) or top(part[4]),
                 glock or top(part[6]) or (keys[1] if len(keys)>2 else None)]
        for c,n in enumerate(choices):
            if n==prevfm[c]:continue
            if prevfm[c]:reg(t,0xb0+c,0)
            if n:
                block=0;num=hz(n[3])*2**20/49716
                while num>1023 and block<7:num/=2;block+=1
                num=round(num)
                reg(t,0xa0+c,num&255);reg(t,0xb0+c,32+4*block+(num>>8))
            prevfm[c]=n
        drum=0
        for k in drums:drum|={35:16,40:8,49:2,51:2,42:1,56:4,68:4,83:1}.get(k,0)
        if rhythm:reg(t,0xbd,32)
        if drum:reg(t,0xbd,32|drum)
        rhythm=drum
    assert not any(prevfm)
    pc=speaker_words(notes,N)
    print('Speaker',2*N,'bytes',sum(x!=y for x,y in zip(pc,pc[1:])),'changes')
    (OUT/'NIGHT.PIT').write_bytes(pack('<%dH'%N,*pc))
    tandy()
    packets('NIGHT.OPL',fm,2)

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    notes,N,controls=read_song(Path(sys.argv[1]))
    print(len(notes),'attacks',N,'ticks')
    mt32()
    compile_chips()

