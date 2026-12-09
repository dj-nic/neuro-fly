"""Stereo fallback zoom preserves full-frame joint coordinates."""

import unittest
from types import SimpleNamespace

import numpy as np

from neuro_fly.leap_demo import StereoDepth


class StereoZoomTests(unittest.TestCase):
    def test_fallback_coordinates_reach_triangulation(self):
        estimator = StereoDepth.__new__(StereoDepth)
        estimator.np = np
        estimator.cameras = {"left": None, "right": None}
        estimator.undistort = lambda image, camera: image
        estimator.detector = estimator.keypoints = estimator.args = None
        estimator.single_hand_frames = {"left": 0, "right": 0}
        estimator.geometry = {}
        sizes = []

        def detect(detector, keypoints, image, args):
            sizes.append(image.shape)
            if image.shape == (160, 235):
                return None, {"joints": []}
            return None, {"joints": [{"pts": [(10, 20)] * 21, "confs": [1] * 21}]}

        def triangulate(left, right, lc, rc, geometry):
            self.assertEqual(left[0], (250, 85))
            self.assertEqual(right[0], (250, 85))
            return np.tile([0, 0, 250], (21, 1)), np.ones(21, dtype=bool)

        estimator.run = detect
        estimator.triangulate = triangulate
        self.assertEqual(estimator.measure(bytes(307200)), 250)
        self.assertEqual(sizes, [(160, 235), (115, 160)] * 2)


if __name__ == "__main__":
    unittest.main()
