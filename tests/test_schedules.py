import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from schedules import apply_control, dose_bar, fractions  # noqa: E402


class TestFractions(unittest.TestCase):
    def test_constant(self):
        self.assertEqual(fractions("constant", 4), [1.0] * 4)

    def test_ramp(self):
        f = fractions("ramp", 50, ramp_tokens=40)
        self.assertEqual(f[0], 0.0)
        self.assertAlmostEqual(f[20], 0.5)
        self.assertEqual(f[40], 1.0)
        self.assertEqual(f[49], 1.0)

    def test_step(self):
        f = fractions("step", 30, step_at=20)
        self.assertTrue(all(x == 0.0 for x in f[:20]))
        self.assertTrue(all(x == 1.0 for x in f[20:]))

    def test_pulse(self):
        f = fractions("pulse", 30, pulse_start=5, pulse_end=10)
        self.assertEqual([i for i, x in enumerate(f) if x], [5, 6, 7, 8, 9])

    def test_sine_signed(self):
        f = fractions("sine", 24, period=24)
        self.assertAlmostEqual(f[0], 0.0)
        self.assertAlmostEqual(f[6], 1.0)
        self.assertAlmostEqual(f[12], 0.0)
        self.assertAlmostEqual(f[18], -1.0)

    def test_sine_pos_range(self):
        f = fractions("sine_pos", 48, period=24)
        self.assertTrue(all(0.0 <= x <= 1.0 for x in f))
        self.assertAlmostEqual(f[0], 0.0)
        self.assertAlmostEqual(max(f), 1.0)

    def test_decay(self):
        f = fractions("decay", 5, tau=10)
        self.assertEqual(f[0], 1.0)
        self.assertTrue(all(f[i] > f[i + 1] for i in range(4)))
        self.assertAlmostEqual(f[1], math.exp(-0.1))

    def test_bad_params(self):
        for kind, kw in [("ramp", dict(ramp_tokens=0)), ("step", dict(step_at=-1)),
                         ("pulse", dict(pulse_start=5, pulse_end=5)),
                         ("sine", dict(period=0)), ("decay", dict(tau=0)),
                         ("nope", {})]:
            with self.assertRaises(ValueError):
                fractions(kind, 3, **kw)


class TestFlip(unittest.TestCase):
    def test_flip(self):
        self.assertEqual(fractions("flip", 6, flip_at=4), [1.0] * 4 + [-1.0] * 2)


class TestDoublePulse(unittest.TestCase):
    def test_windows(self):
        f = fractions("double_pulse", 30, pulse_start=0, pulse_end=3,
                      pulse2_start=10, pulse2_end=13)
        self.assertEqual([i for i, x in enumerate(f) if x], [0, 1, 2, 10, 11, 12])


class TestControls(unittest.TestCase):
    def test_matched_constant_preserves_integrated(self):
        f = fractions("sine", 48, period=24)
        g = apply_control(f, "matched-constant")
        self.assertTrue(all(abs(x - sum(f) / len(f)) < 1e-12 for x in g))
        self.assertAlmostEqual(sum(g), sum(f))

    def test_shuffled_preserves_multiset(self):
        f = fractions("ramp", 40, ramp_tokens=40)
        g = apply_control(f, "shuffled", seed=7)
        self.assertEqual(sorted(g), sorted(f))
        self.assertNotEqual(g, f)

    def test_none(self):
        f = fractions("constant", 3)
        self.assertEqual(apply_control(f, "none"), f)


class TestDoseBar(unittest.TestCase):
    def test_positions(self):
        self.assertEqual(dose_bar(0.0)[10], "|")
        self.assertEqual(dose_bar(1.0)[-1], "|")
        self.assertEqual(dose_bar(-1.0)[0], "|")
        self.assertEqual(len(dose_bar(0.5)), 21)


if __name__ == "__main__":
    unittest.main()
