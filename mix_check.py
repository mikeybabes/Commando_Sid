"""Render the board mix before player gain or limiting."""
from render_rom import *
from build import load
import subprocess,re

def measure(rom,secs):
    cpu=Timing(rom)
    ym=YM2203Pair()
    out=[]
    phase=0
    events={0:33,42:3,56:3,70:3,82:4,98:3,116:3,135:6,170:7,223:3,243:4,257:3,277:3,311:2,348:7,400:3,420:3,440:4,465:3,497:6,532:7,605:3,640:3}
    for i in range(round(secs*62500/262)):
        cpu.irq(events.get(i//4,255))
        for c,r,v in cpu.log:ym.write_reg(c,r,v)
        phase+=(66,65,66,65)[i%4]*8
        x,y=ym.render(phase//3)
        phase%=3
        out.append((x,y))
    return [to_output_rate(np.concatenate(ch)) for ch in zip(*out)]
def loud(x):
    p=subprocess.run(['ffmpeg','-hide_banner','-f','f32le','-ar','44100','-ac','1','-i','pipe:0','-af','ebur128','-f','null','-'],input=x.astype('<f4').tobytes(),capture_output=True)
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS',p.stderr.decode())[-1])
if __name__=='__main__':
    for p in sys.argv[1:]:
        x,y=measure(load(p) if p.endswith('.zip') else Path(p).read_bytes(),236.16)
        print(p,loud(x),loud(x[:529200]),loud(y[:529200]),x.std(),max(abs(x+y)),flush=True)
        # Values are measured before WAV export gain.
