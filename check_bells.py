"""Compare SID 7 to the YM control frequency for two passes of tune 1."""
from math import log2
from pathlib import Path
import sys
from bench import Timing
from sid_reference import Hubbard,read_sid

def audit(sid, rom, baseline=None):
    board=Timing(Path(rom).read_bytes())
    old=Timing(Path(baseline).read_bytes()) if baseline else None
    source=Hubbard(read_sid(sid),1)
    source.tick()
    m=board.m.memory
    prev=2
    changes=0
    errors=[[],[]]
    for irq in range(112675):
        cmd=33 if irq<4 else 255
        board.irq(cmd)
        if old:
            old.irq(cmd)
            assert len(board.log)==len(old.log)
            for new,prior in zip(board.log,old.log):
                if new==prior:continue
                if new[:2]==prior[:2] and 0x40<=new[1]<=0x4e:continue  # Rev 8 mixer trim
                chip,reg,value=new
                assert new[:2]==prior[:2] and reg in (160,161,162,164,165,166)
                assert m[0x4110+32*(reg&3)]==7
                changes+=1
        ch=m[0x4004]-1
        if ch==prev:continue
        prev=ch
        if ch==0:source.tick()
        loop=(source.frames-2)//11808
        if loop>=2:break
        instrument,word,_,_=source.voice(ch)
        addr=0x4100+ch*32
        assert instrument==m[addr+16]
        target=word*985248/2**24
        if instrument!=7 or not m[addr+18] or target<=1:continue
        high,low=m[addr+1:addr+3]
        hz=((high&7)*256+low)*2**(high>>3)*(1500000/36)/2**21
        errors[loop].append(abs(1200*log2(hz/target)))
    if old:print(changes,'changed YM writes excluding levels, all bell pitches')
    for i,row in enumerate(errors):
        print('Loop',i+1,len(row),'checked,',sum(e>100 for e in row),'over a semitone, peak %.2f cents'%max(row))
    assert all(len(row)==1842 and max(row)<100 for row in errors)

if __name__=='__main__':
    audit(*sys.argv[1:])
