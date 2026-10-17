"""Bounded real-ROM reference/FAST comparisons, not hardware correctness proof."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reference', type=Path, required=True)
    p.add_argument('--fast', type=Path, required=True)
    p.add_argument('--rom-dir', type=Path, required=True)
    p.add_argument('--manifest', type=Path, help='fixed list of relative path/sha256 entries; missing/mismatched ROMs fail')
    p.add_argument('--frames', type=int, default=60)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if not 1 <= a.frames <= 1000000: p.error('invalid frame count')
    reference, fast = a.reference.resolve(strict=True), a.fast.resolve(strict=True)
    rows = []
    if a.manifest:
        root = a.rom_dir.resolve(strict=True)
        entries = json.loads(a.manifest.read_text(encoding='utf-8'))['roms']
        roms = []
        for entry in entries:
            rom = (root / entry['path']).resolve(strict=True)
            if not rom.is_relative_to(root): raise ValueError('manifest path escapes ROM directory')
            with rom.open('rb') as fp: sha = hashlib.file_digest(fp, 'sha256').hexdigest()
            if sha != entry['sha256']: raise ValueError('ROM identity mismatch: ' + entry['path'])
            roms.append(rom)
    else:
        roms = sorted(f.resolve() for f in a.rom_dir.rglob('*') if f.suffix.lower() in ('.gb', '.gbc') and f.is_file())
    if not roms: p.error('no ROMs')
    with TemporaryDirectory(prefix='gbc-mode-compare-') as work:
        for rom in roms:
            values = []
            for exe in (reference, fast):
                try:
                    result = subprocess.run([str(exe), str(rom), str(a.frames), 'none'], cwd=work,
                                            capture_output=True, timeout=30)
                    text = result.stdout.decode(errors='replace').replace('\r\n', '\n')
                    signals = re.findall(r'^(?:frames:|pc:|ly:|framebuffer hash:).*$', text, re.M)
                    values.append(dict(returncode=result.returncode, signals=signals,
                                       failure='' if result.returncode == 0 else text[-2000:]))
                except subprocess.TimeoutExpired:
                    values.append(dict(returncode='timeout', signals=[], failure='timeout'))
            matched = all(v['returncode'] == 0 and len(v['signals']) == 4 for v in values) and values[0] == values[1]
            with rom.open('rb') as fp: identity = hashlib.file_digest(fp, 'sha256').hexdigest()
            status = 'match' if matched else ('both_failed' if all(v['returncode'] != 0 for v in values) else 'mismatch')
            rows.append(dict(rom=str(rom), sha256=identity, matched=matched, status=status, reference=values[0], fast=values[1]))
            if not matched: print(status.upper() + ':', rom.name, flush=True)
    report = dict(frames=a.frames, total=len(rows), matched=sum(r['matched'] for r in rows),
                  both_failed=sum(r['status'] == 'both_failed' for r in rows),
                  mismatched=sum(r['status'] == 'mismatch' for r in rows), rows=rows)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'COMPARE total={report["total"]} match={report["matched"]} both_failed={report["both_failed"]} mismatch={report["mismatched"]}')
    return 0 if report['matched'] == report['total'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
