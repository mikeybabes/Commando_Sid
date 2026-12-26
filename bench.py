"""Z80 T-state check. No chip wait states. Start at the IM1 vector."""
from build import load
import sys,z80,statistics

class Timing:
    def __init__(self,rom):
        m=self.m=z80.Z80Machine()
        m.memory[:16384]=rom
        m.set_breakpoint(0x0073)
        self.reg=[0,0]
        self.log=[]
        m.set_write_callback(self.store)
        m.mark_addrs(0x8000,4,m.WRITE_MARK)

    def store(self,a,v):
        if 0x8000<=a<=0x8003:
            c=(a>>1)&1
            if a&1:self.log.append((c,self.reg[c],v))
            else:self.reg[c]=v
        elif 0x4000<=a<0x4800:self.m.memory[a]=v
        else:raise RuntimeError(hex(a))

    def irq(self,cmd):
        self.log.clear()
        m=self.m
        m.memory[0x6000]=cmd
        m.memory[0x47fe:0x4800]=bytes([0x73,0])
        m.sp=0x47fe
        m.pc=0x38
        m.ticks_to_stop=200000
        while m.pc!=0x73:
            m.run()
            if not m.ticks_to_stop:raise RuntimeError(hex(m.pc))
        assert m.sp==0x4800
        return 200000-m.ticks_to_stop+13

def profile(rom,events,n):
    cpu=Timing(rom)
    times=[]
    for i in range(n):
        t=cpu.irq(events.get(i//4,255))
        times.append(t)
    print('first',times[:6],'mean',round(statistics.mean(times)),'peak',max(times),'over 12480',sum(t>12480 for t in times),'peak after IRQ 12',max(times[12:]))
if __name__=='__main__':
    for path in sys.argv[1:]:
        rom=load(path) if path.endswith('.zip') else open(path,'rb').read()
        print(path)
        for events in [{},{0:33},{0:33,10:3,30:4,80:7,96:21,150:22},{0:32,1:33}]:
            profile(rom,events,6000)
