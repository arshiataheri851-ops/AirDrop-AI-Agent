import unittest

import numpy as np

from src.video_observer import Region, Track, classify_track, red_regions, update_tracks


class VideoObserverTests(unittest.TestCase):
    def test_detects_red_component(self):
        frame = np.zeros((120, 160, 3), dtype=np.uint8)
        frame[40:48, 30:65] = (0, 0, 255)
        regions = red_regions(frame)
        self.assertEqual(len(regions), 1)
        self.assertGreaterEqual(regions[0].area, 12)

    def test_ignores_green_component(self):
        frame = np.zeros((120, 160, 3), dtype=np.uint8)
        frame[40:55, 30:65] = (0, 255, 0)
        self.assertEqual(red_regions(frame), [])

    def test_track_motion_classification(self):
        region1 = Region(10, 10, 8, 8, 64.0, 14.0, 14.0)
        region2 = Region(20, 10, 8, 8, 64.0, 24.0, 14.0)
        track = Track(1, 0, 2, [(14.0, 14.0), (19.0, 14.0), (24.0, 14.0)], region2)
        self.assertEqual(classify_track(track), "moving_red_candidate")

    def test_new_track_starts_unconfirmed(self):
        region = Region(10, 10, 8, 8, 64.0, 14.0, 14.0)
        tracks, next_id = update_tracks([], [region], 0, 1)
        self.assertEqual(next_id, 2)
        self.assertEqual(classify_track(tracks[0]), "unconfirmed")


if __name__ == "__main__":
    unittest.main()
