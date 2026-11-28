"""The WebChannel bridge: how often state reaches the interface."""

import json
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

from bandar.app import Application
from bandar.core import config as cfg
from bandar.ui.bridge import STATE_PUSH_MS, Bridge
from tests.helpers import qt, settings, wait_until


class StatePushTests(unittest.TestCase):
    def setUp(self):
        qt()
        self.folder = tempfile.TemporaryDirectory()
        path = Path(self.folder.name) / "config.json"
        config = cfg.empty()
        config["settings"] = settings()
        path.write_text(cfg.dumps(config))
        self.app = Application(path)
        self.bridge = Bridge(self.app, SimpleNamespace(runtime_changed=lambda: None))
        wait_until(lambda: False, 0.3)  # let start-up changes settle
        self.pushes = []
        self.bridge.event.connect(
            lambda text: (
                json.loads(text)["type"] == "state" and self.pushes.append(time.monotonic())
            )
        )

    def tearDown(self):
        self.app.shutdown()
        self.folder.cleanup()

    def test_a_burst_of_changes_is_one_push(self):
        for _ in range(20):
            self.app.stateChanged.emit()
        wait_until(lambda: False, 0.4)
        self.assertEqual(len(self.pushes), 1)

    def test_a_steady_stream_of_changes_is_throttled_but_never_starved(self):
        """Busy forwards (many client connections) change state every few milliseconds."""
        seconds = 1.0
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            self.app.stateChanged.emit()
            wait_until(lambda: False, 0.02)
        wait_until(lambda: False, 0.3)
        most = seconds * 1000 / STATE_PUSH_MS + 2
        self.assertGreaterEqual(len(self.pushes), 4, "changes must keep reaching the interface")
        self.assertLessEqual(len(self.pushes), most, "the interface must not re-render per change")


if __name__ == "__main__":
    unittest.main()
