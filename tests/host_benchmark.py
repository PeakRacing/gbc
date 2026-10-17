"""Repeatable HOST throughput gate. Includes process startup/ROM loading, no SDL pacing.

Use a fixed release rom_test/rom_test_stream/rom_fast_test executable and ROM.
This is not a device benchmark and never certifies MCU real-time performance.
"""
import argparse
import hashlib
import json
import math
import platform
import re
import statistics
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory


def digest(path):
    with path.open('rb') as fp:
        return hashlib.file_digest(fp, 'sha256').hexdigest()


def compare(current, baseline, allowed):
    for key in ('kind', 'machine', 'profile', 'rom_sha256', 'frames', 'repeats', 'warmups'):
        if current[key] != baseline[key]:
            raise ValueError('baseline identity mismatch: ' + key)
    if current['signals'] != baseline['signals']:
        raise ValueError('baseline CPU/video/audio-length signals differ')
    old = baseline['median_fps']
    if old <= 0:
        raise ValueError('baseline median_fps must be positive')
    return current['median_fps'] >= old * (1 - allowed / 100)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--exe', type=Path, required=True)
    p.add_argument('--rom', type=Path, required=True)
    p.add_argument('--profile', required=True, help='compiler/build/mode/audio/cache/render configuration identity')
    p.add_argument('--frames', type=int, default=3600)
    p.add_argument('--repeats', type=int, default=5)
    p.add_argument('--warmups', type=int, default=1)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--baseline', type=Path)
    p.add_argument('--max-regression-percent', type=float, default=10)
    p.add_argument('--min-fps', type=float, help='optional HOST throughput floor, not a hardware acceptance target')
    a = p.parse_args()
    if not 1 <= a.frames <= 100000 or a.repeats < 3 or a.warmups < 1:
        p.error('frames 1..100000, repeats >=3 and warmups >=1 required')
    if not 0 <= a.max_regression_percent < 100 or (a.min_fps is not None and
            (not math.isfinite(a.min_fps) or a.min_fps <= 0)):
        p.error('invalid performance threshold')
    exe, rom = a.exe.resolve(strict=True), a.rom.resolve(strict=True)
    samples, signals = [], None
    with TemporaryDirectory(prefix='gbc-host-benchmark-') as directory:
        for run in range(a.warmups + a.repeats):
            started = time.perf_counter()
            result = subprocess.run([str(exe), str(rom), str(a.frames), 'none'], cwd=directory,
                                    capture_output=True, timeout=600)
            elapsed = time.perf_counter() - started
            output = result.stdout.decode(errors='replace').replace('\r\n', '\n')
            if result.returncode or 'rom smoke test passed' not in output or 'state replay:' in output:
                raise ValueError('use a successful non-replay smoke binary: ' + output[-1000:])
            # Exact final CPU/video state and audio length guard against faster wrong execution.
            found = re.findall(r'^(?:frames:|pc:|ly:|framebuffer hash:|audio:).*$', output, re.M)
            if len(found) != 5 or found[0] != 'frames: ' + str(a.frames):
                raise ValueError('unrecognized/incomplete smoke output')
            if signals is not None and signals != found:
                raise ValueError('non-deterministic emulation signals')
            signals = found
            if run >= a.warmups:
                samples.append(a.frames / elapsed)
            print(f'run {run + 1}: {a.frames / elapsed:.2f} host FPS', flush=True)
    report = dict(kind='gbc-host-throughput-v1', machine=dict(host=platform.node(), system=platform.platform(),
                  cpu=platform.processor()), profile=a.profile, rom_sha256=digest(rom), exe_sha256=digest(exe),
                  frames=a.frames, repeats=a.repeats, warmups=a.warmups, samples_fps=samples,
                  median_fps=statistics.median(samples), min_fps=min(samples), signals=signals,
                  measurement='whole process wall time including ROM load; no display/audio device',
                  max_regression_percent=a.max_regression_percent, required_host_fps=a.min_fps)
    passed = True
    if a.baseline:
        passed = compare(report, json.loads(a.baseline.read_text(encoding='utf-8')), a.max_regression_percent)
    if a.min_fps is not None:
        passed = passed and report['median_fps'] >= a.min_fps
    report['gate_passed'] = passed
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'median={report["median_fps"]:.2f} HOST FPS; gate={"PASS" if passed else "FAIL"}')
    return 0 if passed else 1


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError, subprocess.TimeoutExpired) as error:
        raise SystemExit(str(error))
