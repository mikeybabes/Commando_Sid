"""Run from the V2 player folder with Commando.sid as argument."""
import sys,statistics
from types import SimpleNamespace
from commando_sound.bridge import Bridge
from commando_sound.hubbard import read_sid
class Clock:
    latch=33
    m=bytearray(65536)
    def irq(self):
        self.m[0x4001]=self.latch
        self.latch=255
counts=[]
def write(*args):
    counts[-1]+=1
b=Bridge(SimpleNamespace(cpu=Clock(),ym=SimpleNamespace(write_reg=write)),read_sid(sys.argv[1]))
while not b.driver or not all(b.driver.wraps):
    counts.append(0)
    b.irq((66,65,66,65)[(len(counts)-1)%4])
print(len(counts),sum(counts),statistics.mean(counts),statistics.quantiles(counts,n=100)[-1],max(counts),counts.index(max(counts)))
