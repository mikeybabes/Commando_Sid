"""Compare YM writes between the timing emulator and the bundled player."""
import sys
from pathlib import Path
from bench import Timing
sys.path.insert(0,str(Path(__file__).parent/'player'))
from commando_sound.z80run import Z80

def compare(rom, codes):
    quick=Timing(rom)
    player=Z80(rom)
    player.boot()
    writes=0
    for i,cmd in enumerate(codes):
        player.log.clear()
        player.latch=cmd
        player.irq()
        quick.irq(cmd)
        assert [w[1:] for w in player.log]==quick.log,(i,cmd)
        writes+=len(quick.log)
    print('Matched',writes,'YM writes over',len(codes),'interrupts')

if __name__=='__main__':
    data=Path('cm02_Hubbard_Z80.bin').read_bytes()
    compare(data,[33]*4+[255]*56337)
    compare(data,[c if i<4 else 255 for c in [*range(28),*range(32,46)] for i in range(64)])
