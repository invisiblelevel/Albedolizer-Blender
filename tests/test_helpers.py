import os
import tempfile
import unittest

from helpers import (
    MAP_KEYS,
    PRESET_ITEMS,
    detect_preset_from_filename,
    resolve_output_dir,
)


class HelperTests(unittest.TestCase):
    def test_most_specific_preset_wins(self):
        cases = {
            "oxidized_metal_4k.png": "oxidized_metal",
            "painted-metal_rough.tif": "painted_metal",
            "roof_tiles_old.jpg": "roof_tiles",
            "brick_wall.png": "brick",
            "my-wood-02.exr": "wood",
        }
        for filename, expected in cases.items():
            with self.subTest(filename=filename):
                self.assertEqual(detect_preset_from_filename(filename, "metal"), expected)

    def test_no_substring_false_positives(self):
        self.assertEqual(detect_preset_from_filename("furniture_diffuse.png", "metal"), "metal")
        self.assertEqual(detect_preset_from_filename("nicest_photo.png", "metal"), "metal")
        self.assertEqual(detect_preset_from_filename("brickwall.png", "metal"), "metal")

    def test_falls_back_to_current_preset(self):
        self.assertEqual(detect_preset_from_filename("unknown_tex.png", "stone"), "stone")
        self.assertEqual(detect_preset_from_filename("", "stone"), "stone")

    def test_preset_table_is_unique_and_complete(self):
        keys = [key for key, _label, _description in PRESET_ITEMS]
        self.assertEqual(len(keys), 50)
        self.assertEqual(len(set(keys)), len(keys))
        self.assertEqual(len(MAP_KEYS), 7)

    def test_resolve_output_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            albedo = os.path.join(tmp, "albedo.png")
            self.assertEqual(resolve_output_dir(albedo, ""), os.path.join(tmp, "_pbr"))
            self.assertEqual(resolve_output_dir(albedo, "   "), os.path.join(tmp, "_pbr"))
            self.assertEqual(
                resolve_output_dir(albedo, r"maps\pbr"),
                os.path.join(tmp, "maps", "pbr"),
            )
            self.assertEqual(
                resolve_output_dir(albedo, "./pbr"),
                os.path.join(tmp, "pbr"),
            )

    def test_rejects_escaping_output_subfolders(self):
        with tempfile.TemporaryDirectory() as tmp:
            albedo = os.path.join(tmp, "albedo.png")
            for bad in ("../outside", "maps/../../outside", "/absolute", r"C:\absolute", "."):
                with self.subTest(folder=bad):
                    with self.assertRaises(ValueError):
                        resolve_output_dir(albedo, bad)


if __name__ == "__main__":
    unittest.main()
