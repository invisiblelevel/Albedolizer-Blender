import os
import queue
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cli_bridge  # noqa: E402


def _spawn_python(code):
    return subprocess.Popen(
        [sys.executable, "-u", "-c", code],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        **cli_bridge._platform_process_kwargs(),
    )


class CommandBuilderTests(unittest.TestCase):
    def _cmd(self, **overrides):
        args = dict(
            cli_path="cli.exe",
            albedo_path="albedo.png",
            output_dir="out",
            preset="brick",
            correct_mode="ai",
            ai_model="autolevels",
            maps_string="normal,roughness",
            engine="",
            seamless=False,
            seamless_hipass=True,
            report_path="report.json",
        )
        args.update(overrides)
        return cli_bridge._build_cmd(**args)

    @staticmethod
    def _value_after(cmd, flag):
        return cmd[cmd.index(flag) + 1]

    def test_default_command_is_unchanged(self):
        cmd = self._cmd()
        self.assertIn("--pbr", cmd)
        self.assertEqual(self._value_after(cmd, "--correct"), "ai")
        self.assertEqual(self._value_after(cmd, "--ai-model"), "autolevels")
        self.assertNotIn("--corrected-albedo", cmd)
        self.assertNotIn("--bit-8", cmd)
        self.assertNotIn("--engine", cmd)

    def test_all_optional_flags(self):
        options = {
            "corrected_albedo": True,
            "metallic_map": "metal.png",
            "roughness_map": "rough.png",
            "height_blur": 1.5,
            "normal_strength": 2.25,
            "normal_smooth": 1.2,
            "normal_high_pass": 30.0,
            "normal_threshold": 0.04,
            "ao_radius": 12,
            "ao_intensity": 1.7,
            "rough_base": 0.6,
            "rough_var": 0.2,
            "rough_detail": 1.3,
            "bit_8": "height,normal",
            "bit_16": "ao",
            "normal_format": "directx",
        }
        cmd = self._cmd(
            metallic_override="custom", engine="unreal", seamless=True,
            seamless_hipass=False, options=options,
        )
        self.assertIn("--corrected-albedo", cmd)
        self.assertEqual(self._value_after(cmd, "--metallic"), "custom")
        self.assertEqual(self._value_after(cmd, "--metallic-map"), "metal.png")
        self.assertEqual(self._value_after(cmd, "--roughness"), "custom")
        self.assertEqual(self._value_after(cmd, "--roughness-map"), "rough.png")
        self.assertEqual(self._value_after(cmd, "--height-blur"), "1.5")
        self.assertEqual(self._value_after(cmd, "--normal-strength"), "2.25")
        self.assertEqual(self._value_after(cmd, "--ao-radius"), "12")
        self.assertEqual(self._value_after(cmd, "--bit-8"), "height,normal")
        self.assertEqual(self._value_after(cmd, "--bit-16"), "ao")
        self.assertEqual(self._value_after(cmd, "--normal-format"), "directx")
        self.assertEqual(self._value_after(cmd, "--engine"), "unreal")
        self.assertIn("--seamless", cmd)
        self.assertIn("--seamless-no-hipass", cmd)

    def test_corrected_albedo_is_not_requested_without_correction(self):
        cmd = self._cmd(correct_mode="none", options={"corrected_albedo": True})
        self.assertNotIn("--corrected-albedo", cmd)
        self.assertEqual(self._value_after(cmd, "--correct"), "none")

    def test_custom_metallic_requires_map(self):
        with self.assertRaises(ValueError):
            self._cmd(metallic_override="custom")

    def test_engine_none_is_not_forwarded(self):
        self.assertNotIn("--engine", self._cmd(engine="none"))

    def test_parse_progress(self):
        self.assertEqual(cli_bridge._parse_progress("PROGRESS:42:save_normal"), (42, "save_normal"))
        self.assertEqual(cli_bridge._parse_progress("PROGRESS:140:done"), (100, "done"))
        self.assertEqual(cli_bridge._parse_progress("PROGRESS:-3:load"), (0, "load"))
        self.assertIsNone(cli_bridge._parse_progress("PROGRESS:nope:x"))
        self.assertIsNone(cli_bridge._parse_progress("hello"))


class ProcessTests(unittest.TestCase):
    def test_streams_progress_and_captures_non_progress_output(self):
        proc = _spawn_python(
            "import sys\n"
            "print('hello log', flush=True)\n"
            "print('PROGRESS:25:pbr', flush=True)\n"
            "print('err-like line', file=sys.stderr, flush=True)\n"
            "print('PROGRESS:100:done', flush=True)\n"
        )
        seen = []
        result = cli_bridge._stream_process(proc, 10, lambda p, s: seen.append((p, s)))
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["returncode"], 0)
        self.assertEqual(seen, [(25, "pbr"), (100, "done")])
        self.assertTrue(any("hello log" in line for line in result["tail"]))
        self.assertTrue(any("err-like line" in line for line in result["tail"]))

    def test_timeout_kills_silent_process(self):
        proc = _spawn_python("import time; print('started', flush=True); time.sleep(30)")
        started = time.monotonic()
        result = cli_bridge._stream_process(proc, 0.6)
        elapsed = time.monotonic() - started
        self.assertEqual(result["status"], "timeout")
        self.assertLess(elapsed, 6)
        self.assertIsNotNone(proc.poll())

    def test_cancel_kills_silent_process(self):
        proc = _spawn_python("import time; time.sleep(30)")
        cancel = threading.Event()
        threading.Timer(0.35, cancel.set).start()
        started = time.monotonic()
        result = cli_bridge._stream_process(proc, 30, cancel_flag=cancel)
        elapsed = time.monotonic() - started
        self.assertEqual(result["status"], "cancelled")
        self.assertLess(elapsed, 6)
        self.assertIsNotNone(proc.poll())

    def test_large_stderr_output_does_not_deadlock(self):
        proc = _spawn_python(
            "import sys\n"
            "sys.stderr.write('x' * 1000000 + '\\n')\n"
            "sys.stderr.flush()\n"
            "print('PROGRESS:100:done', flush=True)\n"
        )
        seen = []
        started = time.monotonic()
        result = cli_bridge._stream_process(proc, 10, lambda p, s: seen.append(p))
        self.assertLess(time.monotonic() - started, 8)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(seen, [100])
        self.assertTrue(result["tail"])
        self.assertLessEqual(len(result["tail"]), 30)

    def test_async_reports_failure_for_missing_input(self):
        out = Path(tempfile.gettempdir()) / "albedolizer_missing_input_test"
        q = queue.Queue()
        thread, returned_queue = cli_bridge.run_generate_async(
            "does-not-matter.exe", str(out / "missing.png"), str(out),
            "brick", "none", "autolevels", "normal", result_queue=q,
        )
        thread.join(3)
        self.assertFalse(thread.is_alive())
        msg = returned_queue.get(timeout=1)
        self.assertEqual(msg[0], "done")
        self.assertFalse(msg[1])
        self.assertIn("Albedo not found", msg[2])


if __name__ == "__main__":
    unittest.main()
