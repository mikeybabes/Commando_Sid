"""Compare the supplied 6510 and the built Z80 at matched PAL voice updates."""
from math import log2
from pathlib import Path
import sys
from bench import Timing
from sid_reference import Hubbard,read_sid

def check(sid,rom):
    board=Timing(Path(rom).read_bytes())
    mem=board.m.memory
    source=Hubbard(read_sid(sid),1)
    source.tick()  # C64 setup tick before first note
    previous=3
    errors=[]
    for irq in range(56337):
        board.irq(33 if irq<4 else 255)
        channel=mem[0x4004]-1
        if irq==0 or channel==previous or not 0<=channel<3:
            previous=channel
            continue
        previous=channel
        if channel==0:
            source.tick()
        instrument,word,width,control=source.voice(channel)
        base=0x4100+channel*32
        assert mem[base+16]==instrument,(irq,channel)
        if instrument not in (0,6) or control!=0x41 or not mem[base+18]:
            continue
        high,low=mem[base+1:base+3]
        ym=((high&7)*256+low)*2**(high>>3)*(1500000/36)/2**21
        target=word*985248/2**24
        errors.append(abs(12*log2(ym/target)))
    print(len(errors),'active lead ticks,',sum(e>1 for e in errors),
          'over one semitone. Maximum error %.3f semitones'%max(errors))
    assert len(errors)==5706 and max(errors)<1

if __name__=='__main__':
    check(sys.argv[1],sys.argv[2])
