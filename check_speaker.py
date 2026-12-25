"""Verify the single-line speaker score against the original MIDI and PSG lead."""
from pathlib import Path
from struct import unpack
import sys
from score import OUT, hz, read_song, tandy_parts


def check(midi):
    notes, length, _ = read_song(midi)
    song = unpack('<%dH' % length, (OUT/'NIGHT.PIT').read_bytes())
    # The bell phrase passes to the only pitched part during the pickup.
    # Once the ensemble starts, only the lead may sound.
    lead = [0] * length
    for lane,t,u,key,_,_ in tandy_parts(notes,length):
        if lane == 0:
            lead[t:u] = [round(1193182/hz(key-12))] * (u-t)
    assert song[:310] == tuple(lead[:310])
    assert song[699:] == tuple(lead[699:])
    assert all(v==0 for v in song[507:1084])
    # Confirm that each attack comes from a source note at that tick,
    # allowing for the register chosen for a given voice.
    source = {(t,round(1193182/hz(key+transpose)))
              for t,u,ch,key,v in notes if ch!=10
              for transpose in (-12,0,24)}
    sounds = [(t,v) for t,v in enumerate(song) if v and v != song[t-1]]
    assert len(sounds) == 440 and not set(sounds).difference(source)
    assert all(song[t:t+3] == (v,v,v) for t,v in sounds)
    assert all(190 < 1193182/v < 665 for t,v in sounds)
    assert song[-1] == 0
    print('PC speaker verified',len(sounds),'single notes,',length,'ticks')


if __name__ == '__main__':
    check(Path(sys.argv[1]))

