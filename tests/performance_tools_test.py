"""Gate logic tests with synthetic data, not board performance evidence."""
import unittest
import sys
sys.dont_write_bytecode = True
from copy import deepcopy
from host_benchmark import compare
from board_performance_gate import evaluate


class Gates(unittest.TestCase):
    def test_host_identity_and_threshold(self):
        base = dict(kind='gbc-host-throughput-v1', machine='fixture', profile='release', rom_sha256='a'*64,
                    frames=3600, repeats=3, warmups=1, signals=['same'], median_fps=100)
        current = deepcopy(base)
        current['median_fps'] = 89
        self.assertFalse(compare(current, base, 10))
        current['median_fps'] = 91
        self.assertTrue(compare(current, base, 10))
        current['profile'] = 'different'
        with self.assertRaises(ValueError): compare(current, base, 10)
        current = deepcopy(base); current['signals'] = ['wrong CPU']
        with self.assertRaises(ValueError): compare(current, base, 10)

    def test_board_checks_each_window_and_audio(self):
        data = dict(kind='gbc-board-measurement-v1', board='synthetic', profile='full-audio',
                    rom_sha256='a'*64, firmware_sha256='b'*64, clock_hz=100,
                    samples=[dict(frames=1800, elapsed_ms=30000, audio_underruns=0) for _ in range(3)])
        def check(): return evaluate(data, 'synthetic', 'full-audio', 'a'*64, 100, 59, 0)
        self.assertTrue(check()['passed'])
        data['samples'][0]['frames'] = 1700
        self.assertFalse(check()['passed'])
        data['samples'][0]['frames'] = 1800
        data['samples'][0]['audio_underruns'] = 1
        self.assertFalse(check()['passed'])
        data['samples'][0]['elapsed_ms'] = 100
        with self.assertRaises(ValueError): check()
        data['kind'] = 'gbc-host-throughput-v1'
        with self.assertRaises(ValueError): check()


if __name__ == '__main__':
    unittest.main()
