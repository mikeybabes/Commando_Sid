"""Build a private 16 KiB World sound ROM from both local originals."""
from pathlib import Path
import hashlib,sys,zipfile
from zlib import crc32
from layout import test,read_image

def load(path):
    p=Path(path)
    if p.suffix.lower()=='.zip':
        with zipfile.ZipFile(p) as z:
            rom=z.read('cm02.9f')
    else:
        rom=p.read_bytes()
    if len(rom)!=16384 or crc32(rom)!=0xf9cc4a74:
        raise ValueError('Expected World cm02.9f F9CC4A74')
    return rom

# Offset in the level bank, lower and upper levels (1,3,2,4), algorithms.
# The paired preset offsets are also used by timbre in driver.asm.
patches=[
    (0, [0,12,19,17], [15,20,19,23], 7,0x27),  # lead
    (10,[10,12,11,14], [17,23,22,27], 7,0x27),  # octave
    (20,[3,8,8,15], [14,16,15,19], 7,0x2f),  # bass
    (33,[4,16,14,21], [4,16,14,21],0x34,0x3c), # noise
    (43,[0,12,28,27], [15,20,19,23], 7,0x2f),  # pulse stab
    (54,[3,20,22,25],[25,31,33,37], 7,0x17)]  # bell

def slides(data,rom):
    # Scale the 6510's linear frequency step to the current Yamaha block.
    # A biased 7-bit signed step occupies the original optional operand.
    count=0
    for a,end in ((0x2b16,0x2f5a),(0x0d07,0x0dcd)):
        while a<end:
            f=data[a]
            a+=1
            if f&64:continue
            if f&128:
                value=data[a]
                if value&128:
                    block=rom[0x135+data[a+1]*2]>>3
                    step=round((value&126)*985248*2**21/(2**24*(1500000/36)*2**block))
                    if value&1:step=-step
                    assert -64<=step<64
                    data[a]=192+step
                    count+=1
                a+=1
            a+=1
    assert count==15

def boost(values,steps):
    # Yamaha total level is attenuation. Zero is already full output.
    return [max(0,v-steps) for v in values]

def build(rom,path,steps=11):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!='36baf7ded0e6f6deef82ae9134632dc3fe58279b717ce5e763a33408f1f05e58':
        raise ValueError('Expected the supplied Commando.sid')
    data,used=test(read_image(path))
    slides(data,rom)
    from compact import compact
    compact(data,used)
    out=bytearray(rom)
    for a in used:out[a]=data[a]
    def put(a,s):
        cells=set(range(a,a+len(s)))
        assert not cells & used and a+len(s)<=16384
        used.update(cells)
        out[a:a+len(s)]=s
    from pulse import tables
    put(0xd07,bytes(boost(tables(),steps)))
    from compact import bell_bank
    put(0xdb4,bell_bank(data))
    put(0xdc0,bytes([0x39,0x39,0x29,0x59,0xfa,0x49,0x29,0x19,0,0,0,0,0x29]))
    put(0xe07,bytes([1,5,3,7,2,6,4,9]+[31]*8+[14,15]*4+[0]*8))
    # SID triangular phase, mean step rounded for the lead range.
    curve=bytes([0,9,18,27,27,18,9,0])
    assert all(rom[0x136+2*n]+max(curve)<256 for n in range(55,78))
    put(0xe27,curve)
    for offset,low,high,a,b in patches:
        # Algorithm 4 uses two modulators in the first two hardware
        # slots. Alter only its carriers to preserve the noise character.
        start=2 if (a&7)==4 else 0
        low=low[:start]+boost(low[start:],steps)
        high=high[:start]+boost(high[start:],steps)
        put(0xe2f+offset,bytes(v for pair in zip(low+[a],high+[b]) for v in pair))
    for line in Path(__file__).with_name('driver.hex').read_text().splitlines():
        addr,code=line.split()
        put(int(addr,16),bytes.fromhex(code))
    print('Output CRC32 %08X'%crc32(out))
    return bytes(out)

if __name__=='__main__':
    rom=build(load(sys.argv[1]),sys.argv[2])
    with open(sys.argv[3],'xb') as f:f.write(rom)
