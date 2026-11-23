import unittest
from types import SimpleNamespace

import numpy as np

from stretches.finger_fan import FingerFanStretch
from stretches.prayer_stretch import PrayerStretch


def make_open_fanned_hand():
    points = [SimpleNamespace(x=0.5, y=0.5, z=0.0) for _ in range(21)]
    knuckle_x = {5: 0.40, 9: 0.46, 13: 0.52, 17: 0.58}
    fingertip_x = {5: 0.35, 9: 0.45, 13: 0.55, 17: 0.65}
    joint_y = (0.65, 0.55, 0.45, 0.35)
    progress = (0.0, 1 / 3, 2 / 3, 1.0)

    for mcp, pip, dip, tip in FingerFanStretch.FINGER_JOINTS:
        for index, y, amount in zip((mcp, pip, dip, tip), joint_y, progress):
            x = knuckle_x[mcp] + (
                fingertip_x[mcp] - knuckle_x[mcp]
            ) * amount
            points[index] = SimpleNamespace(x=x, y=y, z=0.0)
    return points


def make_prayer_hand():
    points = [SimpleNamespace(x=0.5, y=0.4, z=0.0) for _ in range(21)]
    points[0] = SimpleNamespace(x=0.5, y=0.8, z=0.0)
    for index, x in zip((5, 9, 13, 17), (0.35, 0.45, 0.55, 0.65)):
        points[index] = SimpleNamespace(x=x, y=0.45, z=0.0)
    points[4] = SimpleNamespace(x=0.5, y=0.59, z=0.0)
    return points


class FingerFanStretchTests(unittest.TestCase):
    def setUp(self):
        self.stretch = FingerFanStretch()
        self.hand = make_open_fanned_hand()
        self.frame = np.zeros((240, 320, 3), dtype=np.uint8)

    def test_detects_straight_fingers_and_fan_threshold(self):
        self.assertEqual(self.stretch.detect_finger_extension(self.hand)[0], "open")
        self.assertTrue(self.stretch.is_fingers_fanned(self.hand))

        self.stretch.minimum_spread_ratio = 1.75
        self.assertFalse(self.stretch.is_fingers_fanned(self.hand))

    def test_rejects_bent_finger(self):
        self.hand[6] = SimpleNamespace(x=0.40, y=0.55, z=0.0)
        self.hand[7] = SimpleNamespace(x=0.45, y=0.55, z=0.0)
        self.hand[8] = SimpleNamespace(x=0.45, y=0.45, z=0.0)

        pose, finger_poses = self.stretch.detect_finger_extension(self.hand)

        self.assertEqual(pose, "bent")
        self.assertEqual(finger_poses[0], "bent")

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


class PrayerStretchTests(unittest.TestCase):
    def setUp(self):
        self.stretch = PrayerStretch()
        self.hand = make_prayer_hand()
        self.frame = np.zeros((240, 320, 3), dtype=np.uint8)
        self.stretch.start()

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
