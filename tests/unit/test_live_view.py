"""HTTP behavior of the diagnostic live view."""

import time
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen

from neuro_fly.live_view import LiveView


class LiveViewTests(unittest.TestCase):
    def test_latest_frame_and_stale_frame(self):
        with LiveView(0) as view:
            base = f"http://127.0.0.1:{view.server.server_port}"
            with self.assertRaises(HTTPError) as unavailable:
                urlopen(base + "/frame.jpg", timeout=2)
            self.assertEqual(unavailable.exception.code, 503)
            view.publish(b"test-jpeg", time.monotonic())
            with urlopen(base + "/frame.jpg", timeout=2) as response:
                self.assertEqual(response.headers.get_content_type(), "image/jpeg")
                self.assertEqual(response.read(), b"test-jpeg")
            with urlopen(base + "/", timeout=2) as response:
                self.assertIn(b"Leap IR Live", response.read())
            view.publish(b"old", time.monotonic() - 3)
            with self.assertRaises(HTTPError) as stale:
                urlopen(base + "/frame.jpg", timeout=2)
            self.assertEqual(stale.exception.code, 503)


if __name__ == "__main__":
    unittest.main()
