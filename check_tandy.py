"""Decode all four PSG voices, including note rests and noise control."""
import math
import sys
from pathlib import Path
from score import OUT, hz, read_song, tandy_parts, tandy_support, tandy_voicing


def check(midi):
    notes, length, _ = read_song(midi)
    expect = [[0]*4 for _ in range(length)]
    piano = {(t,k) for t,u,c,k,v in notes if c == 1}
    drums = {t for t,u,c,k,v in notes if c == 10}
    last = [-100]*4
    original = [*tandy_parts(notes, length), *tandy_support(notes, length)]
    revised = list(tandy_voicing(notes, length))
    changes = cuts = adjustments = 0
    for before, after in zip(original, revised, strict=True):
        lane, start, stop, key, _, _, period = after
        assert before[:2] == (lane, start)
        if lane != 1:
            assert before[2:4] == (stop, key)
        else:
            if key != before[3]:
                assert abs(key-before[3]) <= 2
                assert (start,key) in piano or (start,key+12) in piano
                changes += 1
            if stop != before[2]:
                assert 0 < before[2]-stop <= 3
                cuts += 1
        if lane != 3:
            ideal = 3579545 / (32 * hz(key))
            assert abs(1200*math.log2(period/ideal)) <= 5
            assert abs(period-round(ideal)) <= (lane != 0)
            adjustments += period != round(ideal)
        if lane == 2:
            assert (start,key) in piano or (start,key-12) in piano
            assert start-last[lane] >= 36 and 5 <= stop-start <= 11
        if lane == 3:
            assert start in drums and start-last[lane] >= 15 and stop-start == 3
        last[lane] = start
        for t in range(start, stop):
            assert not expect[t][lane]
            if lane == 2:
                assert expect[t][0] and expect[t][1]
            expect[t][lane] = key if lane == 3 else period
    assert (changes, cuts, adjustments) == (49, 3, 82)
    stream = (OUT / 'NIGHT.PSG').read_bytes()
    assert stream[2:6] == bytes([0x9f, 0xbf, 0xdf, 0xff])
    volumes = [15]*4
    periods = [0]*4
    attacks = [0]*4
    i = t = 0
    while i < len(stream):
        duration, n = stream[i:i+2]
        assert duration and n <= 11 and i+2+n <= len(stream)
        i += 2
        end = i+n
        while i < end:
            v = stream[i]
            i += 1
            assert v & 128
            ch = (v >> 5) & 3
            if v & 16:
                volumes[ch] = v & 15
                assert min(volumes[2:]) >= 9
            else:
                if ch == 3:
                    assert v in (0xe4, 0xe5, 0xe6)
                    periods[ch] = v
                else:
                    assert i < end and stream[i] < 64
                    periods[ch] = (v & 15) + 16 * stream[i]
                    assert periods[ch] > 0
                    i += 1
                attacks[ch] += 1
        now = [periods[c] if volumes[c] < 15 else 0 for c in range(4)]
        for tick in range(t, t+duration):
            assert now == expect[tick], (tick, now, expect[tick])
        t += duration
    assert t == length and volumes == [15]*4
    assert attacks == [430, 443, 186, 367]
    # Independently recover intervals from the actual chip divisors.
    for lead, bass, inner, _ in expect:
        for high, low in ((lead,bass), (lead,inner), (inner,bass)):
            if not high or not low:continue
            interval = round(12*math.log2(low/high))
            assert interval % 12 not in (1,11)
            if interval % 12 == 0:
                assert low == high * 2**(interval//12)
        if inner:
            assert not (round(12*math.log2(inner/lead)) % 12 ==
                        round(12*math.log2(bass/inner)) % 12 == 8)
    assert all(not any(x[:3]) for x in expect[699:1084])
    assert any(x[3] for x in expect[699:1084])
    full = sum(all(x) for x in expect)
    assert 0 < full < length * .06
    print('Lead, bass, harmony, noise:', attacks, 'attacks.')
    print('Active ticks:', [sum(bool(x[c]) for x in expect) for c in range(4)])
    print('All four active:', full, 'of', t, 'ticks')


if __name__ == '__main__':
    check(Path(sys.argv[1]))
