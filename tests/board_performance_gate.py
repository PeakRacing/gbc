"""Validate externally measured MCU runs; never generates or estimates device FPS.

Input JSON: kind=gbc-board-measurement-v1, board, clock_hz, firmware_sha256,
rom_sha256, profile, samples=[{frames,elapsed_ms,audio_underruns},...].
"""
import argparse
import json
import math
import re
import statistics
from pathlib import Path


def evaluate(data, board, profile, rom_sha256, clock_hz, minimum_fps, maximum_underruns):
    if data['kind'] != 'gbc-board-measurement-v1':
        raise ValueError('not an actual board measurement format')
    for key, expected in [('board', board), ('profile', profile), ('rom_sha256', rom_sha256), ('clock_hz', clock_hz)]:
        if data[key] != expected:
            raise ValueError('measurement identity mismatch: ' + key)
    for key in ('rom_sha256', 'firmware_sha256'):
        if not re.fullmatch('[0-9a-f]{64}', data[key]):
            raise ValueError('invalid SHA256: ' + key)
    if len(data['samples']) < 3:
        raise ValueError('at least three on-board samples required')
    rates, underruns = [], 0
    for sample in data['samples']:
        frames, elapsed, gaps = sample['frames'], sample['elapsed_ms'], sample['audio_underruns']
        if type(frames) is not int or frames <= 0 or type(gaps) is not int or gaps < 0:
            raise ValueError('invalid frame/underrun count')
        if type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed < 30000:
            raise ValueError('each on-board sample must last at least 30 seconds')
        rates.append(frames * 1000 / elapsed)
        underruns += gaps
    return dict(kind='gbc-board-gate-v1', median_fps=statistics.median(rates), minimum_sample_fps=min(rates),
                audio_underruns=underruns, passed=min(rates) >= minimum_fps and underruns <= maximum_underruns)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('measurement', type=Path)
    p.add_argument('--board', required=True)
    p.add_argument('--profile', required=True)
    p.add_argument('--rom-sha256', required=True)
    p.add_argument('--clock-hz', type=int, required=True)
    p.add_argument('--min-fps', type=float, required=True)
    p.add_argument('--max-underruns', type=int, default=0)
    a = p.parse_args()
    if not math.isfinite(a.min_fps) or a.min_fps <= 0 or a.clock_hz <= 0 or a.max_underruns < 0:
        p.error('positive clock/FPS and nonnegative underrun budget required')
    result = evaluate(json.loads(a.measurement.read_text(encoding='utf-8')), a.board, a.profile,
                      a.rom_sha256, a.clock_hz, a.min_fps, a.max_underruns)
    print(json.dumps(result, indent=2))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError, TypeError) as error:
        raise SystemExit(str(error))
