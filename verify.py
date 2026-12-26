"""Independent order and event parser plus a timed check of the built ROM."""
from bench import Timing
from build import load
from analyse import read_image,pointers,order
from pathlib import Path
import sys

def expected(b,addr,channel):
    starts=pointers(b,0x5711,45,45)
    clock=0
    inst=0
    notes=[]
    for number in order(b,addr)[:-1]:
        p=starts[number]
        while b[p]!=255:
            flags=b[p]
            p+=1
            if not flags&64:
                if flags&128:
                    if b[p]<128:inst=b[p]
                    p+=1
                notes.append((clock,inst,b[p] if b[p]<=96 else (51 if channel==0 and inst==7 else 71)))
                p+=1
            clock+=1+(flags&31)
    assert clock==3936
    return notes

def run(rom,events,n,collect=False):
    cpu=Timing(rom)
    notes=[[],[],[]]
    times=[]
    peaks=[]
    ssg=[]
    count=0
    for i in range(n):
        cost=cpu.irq(events.get(i//4,255))
        times.append(cost)
        budget=(66,65,66,65)[i%4]*192
        if cost>budget:peaks.append((cost,i))
        if collect:
            ssg.append(tuple(x for x in cpu.log if x[1]<16))
        count=max(count,sum(r>=16 for _,r,_ in cpu.log))
        if events=={0:33} and n==56341:
            def stream(chip):return [(r,v) for c,r,v in cpu.log if c==chip and r in (40,160,161,162,164,165,166)]
            assert stream(0)==stream(1),i
        for chip,reg,v in cpu.log:
            if chip==0 and reg==40 and v>=16:
                ch=v&3
                base=0x4110+32*ch
                row=round((i-1-ch)*131/1875)
                notes[ch].append((row,cpu.m.memory[base],cpu.m.memory[base+2]))
    print('IRQs',n,'mean T',round(sum(times)/n),'max T',max(times),'overruns',len(peaks),'peak FM writes',count)
    return notes,ssg

def verify(stock,patch,sid):
    print('Stock $21')
    run(stock,{0:33},56337)
    print('New $21')
    notes,_=run(patch,{0:33},56341)
    for i,a in enumerate(pointers(sid,0x56ff,3,3)):
        ref=expected(sid,a,i)
        assert notes[i][:len(ref)]==ref
        assert notes[i][len(ref)]==(3936,*ref[0][1:])
        print('Voice',i+1,len(ref),'attacks matched, then loop at row 3936')
    seq={0:33,10:3,30:4,80:7,96:21,150:22}
    print('Short effects run')
    _,ssg=run(patch,seq,6000,True)
    _,ref=run(stock,seq,6000,True)
    assert ssg==ref
    print('SSG writes matched')
    print('20,21 intro handover')
    run(patch,{0:32,1:33},6000)
    print('Sustained effects load')
    stress={0:33}
    for i in range(20,14000,7):
        stress[i]=(3,4,7,6,3,4,20,8,3,4,2,21,3,22)[(i-20)//7%14]
    run(patch,stress,56337)
    run(stock,stress,56337)

if __name__=='__main__':
    verify(load(sys.argv[1]),Path(sys.argv[3]).read_bytes(),read_image(sys.argv[2]))
