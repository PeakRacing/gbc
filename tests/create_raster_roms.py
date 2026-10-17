"""Generate four project-authored raster ROMs and their fixed identity manifest.

No commercial assets. Deterministic SM83 programs repeatedly change video state
at instruction boundaries while all 60 frames execute through the real CPU.
"""
import argparse
import hashlib
import json
from pathlib import Path


def generate(directory):
    directory.mkdir(parents=True, exist_ok=True)
    entries = []
    for name, reg, shift, lcdc in [('bgp', 0x47, 0xE4, 0x91), ('scroll', 0x43, 8, 0x91),
                                   ('window', 0x4B, 16, 0xF1), ('obj', 0x48, 0xE4, 0x93)]:
        rom = bytearray(32768)
        rom[0x100:0x103] = bytes([0xC3, 0x50, 0x01])
        rom[0x134:0x13C] = b'RASTERCI'
        # LCD off; tile0=color1, tile1=color2; map's second tile=1; visible object.
        program = bytearray([0xF3,0xAF,0xE0,0x40,0x21,0x00,0x80,0x36,0xFF,
                             0x21,0x11,0x80,0x36,0xFF,0x21,0x01,0x98,0x36,1,
                             0x21,0x00,0xFE,0x36,16,0x23,0x36,8,0x23,0x36,1,0x23,0x36,0,
                             0x3E,0xE4,0xE0,0x47,0xE0,0x48,0xAF,0xE0,0x4A,
                             0x3E,7,0xE0,0x4B,0x3E,lcdc,0xE0,0x40])
        # Incrementing B gives an instruction-driven value that changes both
        # before/after Mode3 end; toggled video state exposes early snapshots.
        loop = len(program)
        program.extend([0x04,0x78,0xE6,shift,0xE0,reg])
        program.extend([0x18, (loop - (len(program) + 2)) & 255])
        rom[0x150:0x150+len(program)] = program
        check = 0
        for value in rom[0x134:0x14D]: check = (check - value - 1) & 255
        rom[0x14D] = check
        path = directory / (name + '.gb')
        path.write_bytes(rom)
        entries.append(dict(path=path.name, sha256=hashlib.sha256(rom).hexdigest()))
    (directory/'manifest.json').write_text(json.dumps(dict(roms=entries), indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    generate(p.parse_args().directory)
