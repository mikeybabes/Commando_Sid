"""Run the supplied PSID as a control source. No SID audio is mixed."""
from hashlib import sha256
from pathlib import Path
from py65.devices.mpu6502 import MPU


def read_sid(path):
    source = Path(path).read_bytes()
    if sha256(source).hexdigest() != '36baf7ded0e6f6deef82ae9134632dc3fe58279b717ce5e763a33408f1f05e58':
        raise ValueError('This build requires the original 4222-byte Commando.sid')
    return source[126:]


class Hubbard:
    def __init__(self, image, tune):
        self.tune = tune
        self.ram = bytearray(65536)
        self.ram[0x5000:0x6000] = image
        self.cpu = MPU(memory=self.ram)
        self.cpu.a = tune - 1
        self.call(0x5000)
        self.frames = 0
        self.wraps = [0, 0, 0]

    def call(self, pc):
        cpu = self.cpu
        cpu.pc = pc
        cpu.sp = 255
        cpu.stPushWord(0xefff)
        while cpu.pc != 0xf000:
            if cpu.pc == 0x5099:
                self.wraps[cpu.x] += 1
            cpu.step()

    def tick(self):
        self.call(0x5012)
        self.frames += 1

    def voice(self, i):
        a = 0xd400 + i * 7
        m = self.ram
        return (m[0x54fe+i], m[a] | m[a+1]<<8, m[a+2] | (m[a+3]&15)<<8, m[a+4])


class HybridROM(bytes):
    """Original Z80 image plus an independent 6510 address space."""
    def __new__(cls, rom, image):
        obj = super().__new__(cls, rom)
        obj.image = image
        obj.bank = 2
        return obj
