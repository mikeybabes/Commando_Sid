"""Build the optional $5F diagnostic or compare two Commando sound drivers."""
import argparse
from itertools import zip_longest
from pathlib import Path
from zlib import crc32

from commando_sound.render import load_sound_rom, FRAME_RATE
from commando_sound.z80run import Z80


def load(path, original=False):
    data = load_sound_rom(path)
    if len(data) != 0x4000:
        raise ValueError("Expected exactly 16 KiB")
    if original and crc32(data) != 0xF9CC4A74:
        raise ValueError("Reference must be World cm02.9f (F9CC4A74)")
    return data


def probe(original):
    # Route the first channel through a 5-byte event prefix. The original
    # loop targets remain unchanged. No music bytes or FM patches are copied.
    data = bytearray(original)
    if data[0x2AB5:0x2AB7] != b'\xcd\x2a' or data[0x3EAD:0x3EB2] != b'\xff'*5:
        raise ValueError("Unexpected music header or occupied probe area")
    data[0x3EAD:0x3EB2] = bytes.fromhex("5F A5 7F CD 2A")
    data[0x2AB5:0x2AB7] = bytes.fromhex("AD 3E")
    return bytes(data)


def compare(original, candidate, frames, events, check_marker=False):
    boards = [Z80(original), Z80(candidate)]
    for cpu in boards:
        cpu.boot()
    writes = 0
    marker = None
    for frame in range(frames):
        for irq in range(4):
            for cpu in boards:
                if irq == 3:
                    cpu.latch = events.get(frame, 0xff)
                cpu.irq()
            a, b = boards
            if a.log != b.log:
                for i, (left, right) in enumerate(zip_longest(a.log, b.log)):
                    if left != right:
                        raise SystemExit(f"First mismatch at frame {frame}, IRQ {irq}, write {i}: "
                                         f"reference {left}, candidate {right}")
            writes += len(a.log)
            a.log.clear()
            b.log.clear()
            if marker is None and b.m[0x4115] == 0xA5 and a.m[0x4115] != 0xA5:
                marker = b.tick
                print(f"Marker $A5 reached $4115 at interrupt {marker}")
    if check_marker and marker is None:
        raise SystemExit("Probe was not reached. Include 0:21 and allow the theme to start.")
    print(f"Matched {writes:,} YM writes across {frames*4:,} interrupts "
          f"({frames/FRAME_RATE:.2f} board seconds).")
    print(f"Extra interpreted instructions: {boards[1].steps - boards[0].steps}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", help="World commando.zip or cm02.9f")
    parser.add_argument("--candidate", help="modified 16 KiB sound ROM (default: in-memory probe)")
    parser.add_argument("--save-probe", type=Path, help="write probe to a new local file after checks")
    parser.add_argument("--frames", type=int, default=1900)
    parser.add_argument("--events", default="0:21 90:03 120:04 180:15 210:03 260:16",
                        help="quoted list of decimal frame:hex command pairs")
    args = parser.parse_args()
    if args.candidate and args.save_probe:
        parser.error("--save-probe is only available for the built-in test")
    if args.frames < 1:
        parser.error("Use at least one frame")
    events = {}
    for event in args.events.split():
        frame, command = event.split(":")
        frame, command = int(frame), int(command, 16)
        if frame in events or not 0 <= frame < args.frames or command not in (*range(0x2e), 0xff):
            parser.error(f"Bad frame or command: {event}")
        events[frame] = command
    original = load(args.reference, original=True)
    candidate = load(args.candidate) if args.candidate else probe(original)
    print(f"Reference {crc32(original):08X}   Candidate {crc32(candidate):08X}")
    compare(original, candidate, args.frames, events, not args.candidate)
    if args.save_probe:
        with args.save_probe.open("xb") as handle:
            handle.write(candidate)
        print("Saved", args.save_probe)


if __name__ == "__main__":
    main()
