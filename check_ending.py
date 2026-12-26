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
    checked=0
    ending=[]
    for irq in range(57300):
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
        tick=source.frames-2
        checked+=1
        if tick>=11808 or not mem[base+18]:
            continue
        high,low=mem[base+1:base+3]
        ym=((high&7)*256+low)*2**(high>>3)*(1500000/36)/2**21
        target=word*985248/2**24
        if instrument==12:
            errors.append(abs(ym-target))
        if tick>=8808 and target>1:
            ending.append(abs(12*log2(max(.01,ym)/target)))
    print('Instrument updates matched',checked,'wrap counts',source.wraps)
    print('Last minute, pitched ticks above 1 Hz',len(ending),'over a semitone',sum(e>1 for e in ending))
    print('Drum updates',len(errors),'max Hz difference',max(errors))
    assert source.wraps==[1,1,1] and max(errors)<1
if __name__=='__main__':
    check(sys.argv[1],sys.argv[2])
