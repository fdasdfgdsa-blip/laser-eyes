import unittest

import numpy as np

from demo import Demo
from effects import Effects
from timeline import Mix


class EffectsTest(unittest.TestCase):
    def test_styles(self):
        src = Demo()
        _, f = src.read()
        fx = Effects()

        def render(**kw):
            return fx.render(
                f.copy(),
                src.points,
                0.6,
                (0, None, None, None),
                1,
                (255, 100, 170),
                **kw,
            )

        self.assertTrue(np.array_equal(render(strength=0), f))
        self.assertFalse(np.array_equal(render(style=1), render()))
        self.assertFalse(np.array_equal(render(style=2), render()))
        self.assertFalse(np.array_equal(render(prism=0), render()))
        self.assertLess(render(calm=True).sum(), render().sum())

    def test_scene(self):
        scene = Mix().toggle(5, 10)
        self.assertEqual(scene.at(14).starts, (10, 13, None, None))
        self.assertEqual(scene.at(18).starts, (10, None, 17, 18))
        self.assertEqual(scene.at(21).prism, 21)
        self.assertEqual(scene.at(27), Mix())
        self.assertEqual(scene.toggle(0, 12), Mix())

    def test_timers(self):
        mix = Mix().toggle(3, 0).toggle(4, 0).toggle(6, 0)
        self.assertEqual(mix.at(2.5).starts, (None, None, None, 0))
        self.assertEqual(mix.at(3).toggle(6, 3), Mix())
