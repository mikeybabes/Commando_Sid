"""Measure the three Commando subtunes from a local PSID. No audio output."""
from pathlib import Path
import sys
from collections import Counter

def read_image(path):
    data = Path(path).read_bytes()
    if len(data)!=4222 or data[:4]!=b'PSID' or data[124:126]!=b'\0P':
        raise ValueError('Expected the 4222-byte Commando PSID')
    return bytes(0x5000)+data[126:]

def pointers(b,base,step,n):
    return [b[base+i]+256*b[base+step+i] for i in range(n)]

def order(b,a):
    i=a
    while b[i]<0xfe:
        i+=1
    return b[a:i+1]

def pattern(b,a):
    i=a
    instruments=set()
    ticks=0
    events=Counter()
    while b[i]!=255:
        f=b[i]
        ticks+=(f&31)+1
        i+=1
        if f&64:
            events['rest']+=1
            continue
        events['note']+=1
        if f&128:
            if b[i]<128:
                instruments.add(b[i])
                events['select']+=1
            else:
                events['slide']+=1
            i+=1
        i+=1
    return set(range(a,i+1)),instruments,ticks,events

def study(b):
    starts=pointers(b,0x5711,45,45)
    pats=[pattern(b,a) for a in starts]
    for t in range(3):
        addr=pointers(b,0x56ff+t*6,3,3)
        tracks=[order(b,a) for a in addr]
        ids=sorted(set().union(*(x[:-1] for x in tracks)))
        span=set().union(*(pats[i][0] for i in ids))
        ins=set().union(*(pats[i][1] for i in ids))
        events=sum((pats[i][3] for i in ids),Counter())
        print('Tune',t+1, 'divider',b[0x5514+t]+1)
        for a,x in zip(addr,tracks):
            print(f'  ${a:04X}  entries {len(x)-1}  end ${x[-1]:02X}  ticks {sum(pats[i][2] for i in x[:-1])}')
        print('Pattern IDs',ids,'instruments',sorted(ins))
        sizes=[sum(map(len,tracks)),len(span),len(ids)*2,len(ins)*8,7]
        print('Order, pattern, pointer, instrument, header bytes',sizes,'total',sum(sizes))
        print('Unique pattern events',events,'range',hex(min(span)),hex(max(span)))
    print('Patterns (ID, address, bytes including end, ticks, instrument selections)')
    for i,(span,ins,ticks,events) in enumerate(pats):
        print(f'{i:02X} {starts[i]:04X} {len(span):3} {ticks:3}',sorted(ins))
if __name__=='__main__':
    study(read_image(sys.argv[1]))
