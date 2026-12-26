import subprocess,sys,tempfile,re
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
    obj=Path(d)/'driver.bin'
    subprocess.run([sys.executable,'-m','pyz80.pyz80','--obj='+str(obj),'--lstfile=driver.lst','driver.asm'],check=True)
    code=obj.read_bytes()
lines=Path('driver.lst').read_text().splitlines()
starts=[int(l[:4],16) for l in lines if ' org ' in l]
index=[i for i,l in enumerate(lines) if ' org ' in l]+[len(lines)]
offset=0
parts=[]
for a,i,j in zip(starts,index,index[1:]):
    line=next(l for l in reversed(lines[i:j]) if re.match('[0-9A-F]{4} [0-9A-F]{2}',l))
    end=int(line[:4],16)+len(line[5:].split('\t')[0].split())
    if a==0xdf9:end=a+13
    if j==len(lines):end=a+len(code)-offset
    print(hex(a),hex(end),end-a)
    size=end-a
    parts.append(f'{a:04X} '+code[offset:offset+size].hex())
    offset+=size
assert offset==len(code)
Path('driver.hex').write_text('\n'.join(parts)+'\n')
