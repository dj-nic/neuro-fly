"""Checks for bounded servo control using a simulated persistent PWM process."""

import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from neuro_fly.leap_demo import ServoController


class ServoControllerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name)
        self.log = self.path / "commands"
        self.program = self.path / "servo"
        self.program.write_text(
            "#!/usr/bin/env python3\n"
            "import sys\n"
            f"log = open({str(self.log)!r}, 'w', buffering=1)\n"
            "print('READY', flush=True)\n"
            "for line in sys.stdin:\n"
            "    width = int(line)\n"
            "    print(width, file=log)\n"
            "    print(f'ACCEPTED {width}', flush=True)\n"
        )
        self.program.chmod(0o755)
        self.pinctrl = patch("neuro_fly.leap_demo.subprocess.run")
        self.pinctrl.start()
        self.addCleanup(self.pinctrl.stop)
        self.addCleanup(self.temp.cleanup)

    def test_bounded_commands_hold_and_return(self):
        servo = ServoController(self.program)
        try:
            servo.update(0.5)
            deadline = time.monotonic() + 2
            while servo.current < 870 and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertEqual(servo.current, 870)
            servo.update(1.0)
            deadline = time.monotonic() + 2
            while servo.current < 1090 and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertEqual(servo.current, 1090)
            servo.inhibit()
            servo.wait_until_idle()
        finally:
            servo.close()
        values = [int(value) for value in self.log.read_text().splitlines()]
        self.assertEqual(values[0], 650)
        self.assertEqual(values[-1], 650)
        self.assertIn(1090, values)
        self.assertTrue(all(650 <= value <= 1090 for value in values))

    def test_rejects_nonfinite_and_out_of_range(self):
        servo = ServoController(self.program)
        try:
            for value in (float("nan"), -0.01, 1.01, True):
                with self.assertRaises(ValueError):
                    servo.update(value)
        finally:
            servo.close()

    def test_backend_exit_is_reported(self):
        self.program.write_text("#!/usr/bin/env python3\nprint('READY', flush=True)\n")
        servo = ServoController(self.program)
        try:
            deadline = time.monotonic() + 3
            while not servo.failure and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertIsNotNone(servo.failure)
            with self.assertRaises(RuntimeError):
                servo.update(0.5)
        finally:
            with self.assertRaises(RuntimeError):
                servo.close()


if __name__ == "__main__":
    unittest.main()
