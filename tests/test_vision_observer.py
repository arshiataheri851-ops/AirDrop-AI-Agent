import unittest
import numpy as np
from src.vision_observer import detect_red_regions

class VisionObserverTests(unittest.TestCase):
    def test_detects_red_horizontal_region(self):
        image=np.zeros((120,200,3),dtype=np.uint8); image[30:38,40:110]=(255,0,0)
        found=detect_red_regions(image); self.assertEqual(len(found),1)
        self.assertGreaterEqual(found[0].width,60); self.assertEqual(found[0].label,"red_region_candidate")
    def test_ignores_green_region(self):
        image=np.zeros((120,200,3),dtype=np.uint8); image[30:38,40:110]=(0,255,0)
        self.assertEqual(detect_red_regions(image),[])
    def test_rejects_invalid_shape(self):
        with self.assertRaises(ValueError): detect_red_regions(np.zeros((10,10),dtype=np.uint8))

if __name__ == "__main__": unittest.main()
