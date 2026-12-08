import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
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
        self.window.stretch_counts_path.parent.mkdir(parents=True)
        self.window.stretch_counts = {
            "circle_1": 0,
            "circle_2": 0,
            "finger_fan": 0,
        }
        self.window._update_stretch_count_labels()
        self.window.detect_hands = lambda _frame: []
        self.window.show_frame = lambda _frame: None

    def tearDown(self):
        self.window.close()
        self.temp_dir.cleanup()
        self.capture_patcher.stop()
        self.landmarker_patcher.stop()
        self.application.processEvents()

    def test_continue_opens_camera_app(self):
        self.assertIs(
            self.window.screen_stack.currentWidget(),
            self.window.welcome_screen,
        )
        self.assertIsNone(self.window.cap)
        self.assertFalse(self.window.timer.isActive())

        self.window.continue_button.click()

        self.assertIs(self.window.screen_stack.currentWidget(), self.window.container)
        self.assertIsNotNone(self.window.cap)
        self.assertTrue(self.window.timer.isActive())
        self.window.timer.stop()

    def test_controls_accept_tab_focus(self):
        controls = (
            self.window.continue_button,
            self.window.thumb_flex_button,
            self.window.thumb_flex_video_button,
            self.window.finger_fan_button,
            self.window.finger_fan_video_button,
            self.window.zoom_slider,
            self.window.help_button,
        )
        for control in controls:
            self.assertEqual(control.focusPolicy(), Qt.TabFocus)

        self.assertEqual(
            self.window.finger_fan_threshold_slider.focusPolicy(),
            Qt.TabFocus,
        )
        self.assertEqual(self.window.windowTitle(), "Hand Stretch Guide")

    def test_tab_cycles_between_visible_controls(self):
        self.window.show()
        self.window.continue_button.setFocus()
        self.application.processEvents()

        QTest.keyClick(self.window.continue_button, Qt.Key_Tab)
        self.application.processEvents()

        self.assertIs(
            QApplication.focusWidget(),
            self.window.continue_button,
        )

        self.window.continue_to_app()
        self.application.processEvents()
        QTest.keyClick(self.window.thumb_flex_button, Qt.Key_Tab)
        self.application.processEvents()

        self.assertIs(
            QApplication.focusWidget(),
            self.window.thumb_flex_video_button,
        )

    def test_finger_fan_video_button_uses_its_example_video(self):
        self.window.video_player = Mock()

        self.window.finger_fan_video_button.click()

        video_url = self.window.video_player.setSource.call_args.args[0]
        expected_path = (
            Path(__file__).resolve().parent.parent
            / "resources"
            / "videos"
            / "stretch-example-1.mp4"
        )
        self.assertEqual(video_url.toLocalFile(), str(expected_path))

    def test_circle_milestones_update_and_persist_count_once(self):
        self.window.continue_button.click()
        self.window.timer.stop()
        self.window.thumb_flex_stretch.active = True
        process_count = 0

        def progress_stretch(_frame, _hand):
            nonlocal process_count
            process_count += 1
            if process_count == 1:
                self.window.thumb_flex_stretch.thumb_stage = 1
                return "Cancel positioning"
            self.window.thumb_flex_stretch.active = False
            return "Start again"

        self.window.thumb_flex_stretch.process_frame = progress_stretch
        self.window.update_frame()
        self.assertEqual(self.window.stretch_counts["circle_1"], 1)
        self.assertEqual(self.window.stretch_counts["circle_2"], 0)

        self.window.update_frame()
        self.window.update_frame()

        self.assertEqual(self.window.stretch_counts["circle_1"], 1)
        self.assertEqual(self.window.stretch_counts["circle_2"], 1)
        self.assertEqual(self.window.stretch_counts["finger_fan"], 0)
        self.assertEqual(
            self.window.thumb_flex_stretch.circle_completion_counts,
            (1, 1),
        )
        self.assertEqual(
            json.loads(
                self.window.stretch_counts_path.read_text(encoding="utf-8")
            ),
            {"circle_1": 1, "circle_2": 1, "finger_fan": 0},
        )
        self.assertIn("Outer: 1", self.window.thumb_flex_counts_label.text())
        self.assertIn("Inner: 1", self.window.thumb_flex_counts_label.text())
        self.assertEqual(
            self.window.finger_fan_counts_label.text(),
            "Completed: 0",
        )

    def test_legacy_thumb_flex_count_seeds_both_circle_counts(self):
        self.window.stretch_counts_path.write_text(
            json.dumps({"prayer": 7, "finger_fan": 8}),
            encoding="utf-8",
        )

        counts = self.window._load_stretch_counts()

        self.assertEqual(
            counts,
            {"circle_1": 7, "circle_2": 7, "finger_fan": 8},
        )

    def test_reset_scores_clears_and_saves_without_confirmation(self):
        self.window.stretch_counts = {
            "circle_1": 3,
            "circle_2": 2,
            "finger_fan": 4,
        }
        self.window.thumb_flex_stretch.set_circle_completion_counts(3, 2)
        self.window._update_stretch_count_labels()

        self.window.reset_stretch_counts()

        self.assertEqual(
            self.window.stretch_counts,
            {"circle_1": 0, "circle_2": 0, "finger_fan": 0},
        )
        self.assertEqual(
            self.window.thumb_flex_stretch.circle_completion_counts,
            (0, 0),
        )
        self.assertEqual(
            json.loads(
                self.window.stretch_counts_path.read_text(encoding="utf-8")
            ),
            {"circle_1": 0, "circle_2": 0, "finger_fan": 0},
        )
