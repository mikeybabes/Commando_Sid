"""Pack common two- and four-row notes after converting the slide operands."""
def compact(data,used):
    src=bytes(data)
    out=bytearray()
    address={}
    for start,end in [(0x2b16,0x2f5a),(0xd07,0xdcd)]:
        used.difference_update(range(start,end))
        p=start
        while p<end:
            address[p]=0x2b16+len(out)
            f=src[p]
            p+=1
            if f==255 or f&64:
                out.append(f)
            elif f==131 and src[p:p+2]==bytes([3,46]):
                out.append(0x40)
                p+=2
            elif f in (129,131) and src[p]<13:
                k=src[p]
                assert f==131 or k<7
                out.extend(((0x18 if f==129 else 0x30)+k,min(96,src[p+1]) if src[p+1]<=96 else 71))
                p+=2
            elif f==133 and src[p]==2:
                out.extend((0x2f,src[p+1]))
                p+=2
            elif f==5 and 50<=src[p]<=65:
                out.append(0x50+src[p]-50)
                p+=1
            elif f==7 and 48<=src[p]<=79:
                out.append(0x60+src[p]-48)
                p+=1
            elif f==1 and src[p]==104:
                out.append(128+71-27)
                p+=1
            elif f in (1,3) and 27<=src[p]<=89:
                out.append(128+(f-1)*32+src[p]-27)
                p+=1
            else:
                assert f&1
                out.append((f&126) if f&128 else f)
                if f&128:
                    out.append(src[p])
                    p+=1
                out.append(src[p])
                p+=1
        assert p==end
    for i in range(0x2abb,0x2af9,2):
        data[i:i+2]=address[int.from_bytes(src[i:i+2],'little')].to_bytes(2,'little')
    stop=0x2b16+len(out)
    assert stop<=0x2f5a
    data[0x2b16:stop]=out
    used.update(range(0x2b16,stop))
    print('Packed pattern bytes',len(out),'first free',hex(stop))

def bell_bank(data):
    """Map high-octave reads in this SID to in-range YM indices.
    Values come from the SID state during each of the two pattern strikes.
    Bit 7 requests the mid-note change in pattern 22.
    """
    bank=bytearray(12)
    for pattern_id,entries in {
        19: [(2,18),(18,47)],
        20: [(2,32),(21,32)],
        21: [(2,70),(19,66)],
        22: [(2,32),(3,128+18),(18,32),(19,128+50)]
    }.items():
        pos=0x2abb+2*(pattern_id-1)
        start=int.from_bytes(data[pos:pos+2],'little')
        for offset,note in entries:
            cursor=(start+offset)&255
            x=(cursor+38)&255
            index=(((x>>3|x<<5)^cursor)-2)&15
            assert not bank[index] or bank[index]==note
            bank[index]=note
    return bank
