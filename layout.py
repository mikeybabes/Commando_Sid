"""Dry run only. Allocate and read back tune 1 in two candidate ROM ranges."""
from itertools import groupby
from analyse import read_image, pointers, order, pattern
import sys


def pack(track):
    result = bytearray()
    for index, group in groupby(track[:-1]):
        assert 1 <= index <= 31
        count = len(list(group))
        while count:
            take = min(8,count)
            result.append(((take-1)<<5) | index)
            count -= take
    result.append(0)  # FF is taken by eight repetitions of pattern 31
    return result


def unpack(memory, address):
    result = bytearray()
    while memory[address]:
        token = memory[address]
        result.extend([token & 31] * ((token >> 5)+1))
        address += 1
    return result + b'\xff'


def word(i):
    return i.to_bytes(2, 'little')


def test(b):
    mem = bytearray(16384)
    used = set()
    def put(a,data,name):
        cells=set(range(a,a+len(data)))
        assert not used.intersection(cells)
        assert (0x2ab4<=a<a+len(data)<=0x2f62 or 0xca7<=a<a+len(data)<=0xea7)
        used.update(cells)
        mem[a:a+len(data)]=data
        print(f'${a:04X}-${a+len(data)-1:04X} {len(data):4} {name}')
        return a+len(data)

    starts = pointers(b,0x5711,45,45)
    tracks = [order(b,a) for a in pointers(b,0x56ff,3,3)]
    assert set().union(*(x[:-1] for x in tracks)) == set(range(1,32))
    blobs = [pack(x) for x in tracks]
    locations = [0x2ab4+7+62, 0xca7, 0xca7+len(blobs[1])]
    first=locations[0]+len(blobs[0])
    second=locations[2]+len(blobs[2])
    def relocate(a):
        return first+a-0x5889 if a<0x5ccd else second+a-0x5ccd
    put(0x2ab4,bytes([b[0x5514]])+b''.join(map(word,locations)),'divider reload and three order pointers')
    put(0x2abb,b''.join(word(relocate(a)) for a in starts[1:32]),'pattern addresses, IDs 1 to 31')
    for i,(a,x) in enumerate(zip(locations,blobs)):
        put(a,x,f'voice {i+1} packed order')
    put(first,b[0x5889:0x5ccd],'first pattern block')
    put(second,b[0x5ccd:0x5d93],"second pattern block")
    def read(a):
        return int.from_bytes(mem[a:a+2],'little')
    assert mem[0x2ab4]==b[0x5514]
    for i,track in enumerate(tracks):
        assert unpack(mem,read(0x2ab5+2*i))==track
    for i,a in enumerate(starts[1:32]):
        length=len(pattern(b,a)[0])
        addr=read(0x2abb+2*i)
        assert mem[addr:addr+length]==b[a:a+length]
    return mem,used
