import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from stretches.finger_fan import FingerFanStretch
from stretches.thumb_flex import ThumbFlexStretch


def make_spread_hand():
    points = [SimpleNamespace(x=0.5, y=0.5, z=0.0) for _ in range(21)]
    points[5] = SimpleNamespace(x=0.40, y=0.65, z=0.0)
    points[17] = SimpleNamespace(x=0.58, y=0.65, z=0.0)
    points[8] = SimpleNamespace(x=0.35, y=0.35, z=0.0)
    points[20] = SimpleNamespace(x=0.65, y=0.35, z=0.0)
    return points


def make_thumb_flex_hand():
    points = [SimpleNamespace(x=0.5, y=0.4, z=0.0) for _ in range(21)]
    points[0] = SimpleNamespace(x=0.5, y=0.8, z=0.0)
    for index, x in zip((5, 9, 13, 17), (0.35, 0.45, 0.55, 0.65)):
        points[index] = SimpleNamespace(x=x, y=0.45, z=0.0)
    points[4] = SimpleNamespace(x=0.53, y=0.59, z=0.0)
    return points


class FingerFanStretchTests(unittest.TestCase):
    def setUp(self):
        self.stretch = FingerFanStretch()
        self.hand = make_spread_hand()
        self.frame = np.zeros((240, 320, 3), dtype=np.uint8)

    def test_detects_gap_and_respects_spread_threshold(self):
        self.assertTrue(self.stretch.is_fingers_fanned(self.hand))

        self.stretch.minimum_spread_ratio = 1.75
        self.assertFalse(self.stretch.is_fingers_fanned(self.hand))

    def test_counts_gap_without_checking_other_finger_poses(self):
        self.stretch.start()
        for _ in range(self.stretch.HOLD_FRAMES):
            button_text = self.stretch.process_frame(
                self.frame.copy(),
                self.hand,
            )

        self.assertFalse(self.stretch.active)
        self.assertEqual(button_text, "Start again")

    def test_small_gap_resets_hold(self):
        self.stretch.start()
        for _ in range(4):
            self.stretch.process_frame(self.frame.copy(), self.hand)
        self.assertEqual(self.stretch.hold_frames, 4)

        self.hand[8] = SimpleNamespace(x=0.48, y=0.35, z=0.0)
        self.hand[20] = SimpleNamespace(x=0.50, y=0.35, z=0.0)
        self.stretch.process_frame(self.frame.copy(), self.hand)

        self.assertEqual(self.stretch.hold_frames, 0)

    def test_lost_hand_resets_hold_without_cancelling(self):
        self.stretch.start()
        for _ in range(4):
            self.stretch.process_frame(self.frame.copy(), self.hand)
        self.assertEqual(self.stretch.hold_frames, 4)

        self.stretch.process_frame(self.frame.copy(), None)

        self.assertTrue(self.stretch.active)
        self.assertEqual(self.stretch.hold_frames, 0)

    def test_completes_after_required_consecutive_frames(self):
        self.stretch.start()
        for _ in range(self.stretch.HOLD_FRAMES - 1):
            button_text = self.stretch.process_frame(
                self.frame.copy(),
                self.hand,
            )
        self.assertTrue(self.stretch.active)
        self.assertEqual(button_text, "Cancel Finger Fan Stretch")

        button_text = self.stretch.process_frame(self.frame.copy(), self.hand)

        self.assertFalse(self.stretch.active)
        self.assertEqual(button_text, "Start again")


class ThumbFlexStretchTests(unittest.TestCase):
    def setUp(self):
        self.stretch = ThumbFlexStretch()
        self.hand = make_thumb_flex_hand()
        self.frame = np.zeros((240, 320, 3), dtype=np.uint8)
        self.stretch.start()

    def draw_target_radii(self):
        with patch("stretches.thumb_flex.cv2.circle") as draw_circle:
            self.stretch.process_frame(self.frame.copy(), self.hand)
        return [call.args[2] for call in draw_circle.call_args_list[:2]]

    def test_target_center_is_biased_toward_pinky(self):
        with patch("stretches.thumb_flex.cv2.circle") as draw_circle:
            self.stretch.process_frame(self.frame.copy(), self.hand)

        circle_centers = [call.args[1] for call in draw_circle.call_args_list]
        expected_center = (int(0.53 * 320), int(0.59 * 240))
        self.assertEqual(circle_centers[:2], [expected_center] * 2)
        self.assertEqual(len(circle_centers), 3)

    def test_target_size_depends_on_its_completion_count(self):
        initial_radii = self.draw_target_radii()
        for _ in range(10):
            hold_radii = self.draw_target_radii()
        self.assertEqual(hold_radii, initial_radii)

        self.stretch.set_circle_completion_counts(2, 0)
        circle_1_radii = self.draw_target_radii()
        self.assertLess(circle_1_radii[0], initial_radii[0])
        self.assertEqual(circle_1_radii[1], initial_radii[1])

        self.stretch.set_circle_completion_counts(0, 2)
        circle_2_radii = self.draw_target_radii()
        self.assertEqual(circle_2_radii[0], initial_radii[0])
        self.assertLess(circle_2_radii[1], initial_radii[1])

        self.stretch.set_circle_completion_counts(20, 0)
        minimum_radii = self.draw_target_radii()
        self.assertEqual(
            minimum_radii[0],
            int(initial_radii[0] * self.stretch.MIN_TARGET_RADIUS_RATIO),
        )

    def test_advances_each_stage_after_hold_and_completes(self):
        for _ in range(self.stretch.STAGE_HOLD_FRAMES):
            button_text = self.stretch.process_frame(
                self.frame.copy(),
                self.hand,
            )
        self.assertEqual(self.stretch.thumb_stage, 1)
        self.assertTrue(self.stretch.active)
        self.assertEqual(button_text, "Cancel positioning")

        for _ in range(self.stretch.STAGE_HOLD_FRAMES * 2):
            button_text = self.stretch.process_frame(
                self.frame.copy(),
                self.hand,
            )

        self.assertFalse(self.stretch.active)
        self.assertEqual(button_text, "Start again")

    def test_missing_hand_resets_hold_but_keeps_current_stage(self):
        for _ in range(self.stretch.STAGE_HOLD_FRAMES):
            self.stretch.process_frame(self.frame.copy(), self.hand)
        for _ in range(5):
            self.stretch.process_frame(self.frame.copy(), self.hand)

        self.stretch.process_frame(self.frame.copy(), None)

        self.assertEqual(self.stretch.thumb_stage, 1)
        self.assertEqual(self.stretch.thumb_in_palm_frames, 0)
