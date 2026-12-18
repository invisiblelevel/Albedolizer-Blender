import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cli_bridge  # noqa: E402
from tests.png_utils import read_png_bit_depth, write_test_png  # noqa: E402


CLI = ROOT / "cli" / "albedolizer_cli.exe"


@unittest.skipUnless(CLI.is_file(), "bundled Albedolizer CLI is not present")
class BundledCliIntegrationTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="albedolizer_test_")
        self.tmp = Path(self._tmp.name)
        self.src = self.tmp / "brick_wall.png"
        write_test_png(self.src)

    def tearDown(self):
        self._tmp.cleanup()

    def test_corrected_albedo_advanced_options_bit_depth_and_stale_report(self):
        out = self.tmp / "out"
        out.mkdir()
        stale = out / "report.json"
        stale.write_text(
            json.dumps({"ok": True, "maps": {"bogus": "stale.png"}}),
            encoding="utf-8",
        )
        progress = []
        options = {
            "corrected_albedo": True,
            "normal_strength": 2.25,
            "ao_radius": 7,
            "rough_base": 0.6,
            "bit_8": "height,normal",
        }
        ok, result = cli_bridge.run_generate(
            str(CLI), str(self.src), str(out), "brick", "ai", "autolevels",
            "height,normal,ao,roughness,metallic,edge,orm", timeout=90,
            progress_callback=lambda p, s: progress.append((p, s)),
            options=options,
        )
        self.assertTrue(ok, result)
        self.assertNotIn("bogus", result["maps"])
        self.assertIn("albedo", result["maps"])
        self.assertTrue(Path(result["maps"]["albedo"]).is_file())
        self.assertTrue(progress)
        self.assertEqual(read_png_bit_depth(result["maps"]["height"]), 8)
        self.assertEqual(read_png_bit_depth(result["maps"]["normal"]), 8)
        self.assertEqual(read_png_bit_depth(result["maps"]["ao"]), 8)
        self.assertEqual(result["args"]["normal_strength"], 2.25)
        self.assertEqual(result["args"]["ao_radius"], 7)
        self.assertEqual(result["args"]["rough_base"], 0.6)
        self.assertEqual(result["args"]["bit_8"], "height,normal")
        self.assertEqual(json.loads(stale.read_text(encoding="utf-8"))["maps"], {"bogus": "stale.png"})
        self.assertEqual(list(out.glob("albedolizer_report_*.json")), [])

    def test_custom_metallic_and_roughness_maps(self):
        out = self.tmp / "custom_out"
        options = {
            "metallic_map": str(self.src),
            "roughness_map": str(self.src),
            "bit_16": "metallic,roughness",
        }
        ok, result = cli_bridge.run_generate(
            str(CLI), str(self.src), str(out), "brick", "none", "autolevels",
            "metallic,roughness", metallic_override="custom", timeout=90,
            options=options,
        )
        self.assertTrue(ok, result)
        self.assertEqual(result["params"]["metallic_mode"], "custom")
        self.assertEqual(result["params"]["roughness_mode"], "custom")
        self.assertEqual(read_png_bit_depth(result["maps"]["metallic"]), 16)
        self.assertEqual(read_png_bit_depth(result["maps"]["roughness"]), 16)

    def test_invalid_input_cannot_reuse_stale_success_report(self):
        out = self.tmp / "stale_out"
        out.mkdir()
        (out / "report.json").write_text(
            json.dumps({"ok": True, "maps": {"normal": "old.png"}}),
            encoding="utf-8",
        )
        bad = self.tmp / "not_an_image.png"
        bad.write_text("not a png", encoding="ascii")
        ok, result = cli_bridge.run_generate(
            str(CLI), str(bad), str(out), "brick", "none", "autolevels",
            "normal", timeout=60,
        )
        self.assertFalse(ok)
        self.assertIn("CLI exit", result)
        self.assertEqual(list(out.glob("albedolizer_report_*.json")), [])


if __name__ == "__main__":
    unittest.main()
