import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from main import CameraWindow


class FakeCapture:
    def read(self):
        return True, np.zeros((120, 160, 3), dtype=np.uint8)

    def release(self):
        pass


class FakeLandmarker:
    def close(self):
        pass


class CameraWindowCountTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = QApplication.instance() or QApplication([])

    def setUp(self):
        self.capture_patcher = patch(
            "main.cv2.VideoCapture",
            return_value=FakeCapture(),
        )
        self.landmarker_patcher = patch(
            "main.vision.HandLandmarker.create_from_options",
            return_value=FakeLandmarker(),
        )
        self.capture_patcher.start()
        self.landmarker_patcher.start()
        self.window = CameraWindow()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.window.stretch_counts_path = (
            Path(self.temp_dir.name) / "data" / "stretch_counts.json"
        )
        self.window.stretch_counts = {"prayer": 0, "finger_fan": 0}
        self.window._update_stretch_counts_label()
        self.window.detect_hands = lambda _frame: []
        self.window.show_frame = lambda _frame: None

    def tearDown(self):
        self.window.close()
        self.temp_dir.cleanup()
        self.capture_patcher.stop()
        self.landmarker_patcher.stop()
        self.application.processEvents()

    def test_frame_completion_updates_and_persists_count_once(self):
        self.window.prayer_stretch.active = True

        def complete_stretch(_frame, _hand):
            self.window.prayer_stretch.active = False
            return "Start again"

        self.window.prayer_stretch.process_frame = complete_stretch
        self.window.update_frame()
        self.window.update_frame()

        self.assertEqual(self.window.stretch_counts["prayer"], 1)
        self.assertEqual(self.window.stretch_counts["finger_fan"], 0)
        self.assertEqual(
            json.loads(
                self.window.stretch_counts_path.read_text(encoding="utf-8")
            ),
            {"prayer": 1, "finger_fan": 0},
        )
        self.assertIn("Thumb Flex 1", self.window.stretch_counts_label.text())
