import math

import cv2


class PrayerStretch:
    THUMB_STAGE_RADIUS_RATIOS = (0.38, 0.25)
    PALM_CENTER_PINKY_BIAS = 0.10
    REQUIRED_HOLD_FRAMES = 105
    STAGE_HOLD_FRAMES = (
        REQUIRED_HOLD_FRAMES // len(THUMB_STAGE_RADIUS_RATIOS)
    )

    def __init__(self):
        self.active = False
        self.thumb_in_palm_frames = 0
        self.thumb_stage = 0

    def reset(self):
        self.active = False
        self.thumb_in_palm_frames = 0
        self.thumb_stage = 0

    def start(self):
        self.reset()
        self.active = True
        return "Cancel positioning"

    def cancel(self):
        self.reset()
        return "Prayer Stretch"

    def process_frame(self, frame_rgb, hand):
        if hand is None:
            self.thumb_in_palm_frames = 0
            return "Cancel positioning"

        height, width = frame_rgb.shape[:2]
        palm_indices = (5, 9, 13, 17)
        knuckle_line_x = sum(hand[index].x for index in palm_indices) / len(
            palm_indices
        )
        knuckle_line_y = sum(hand[index].y for index in palm_indices) / len(
            palm_indices
        )
        palm_center_x = (
            hand[0].x * 0.40
            + knuckle_line_x * 0.60
            + (hand[17].x - knuckle_line_x) * self.PALM_CENTER_PINKY_BIAS
        )
        palm_center_y = (
            hand[0].y * 0.40
            + knuckle_line_y * 0.60
            + (hand[17].y - knuckle_line_y) * self.PALM_CENTER_PINKY_BIAS
        )
        palm_center = (int(palm_center_x * width), int(palm_center_y * height))
        thumb_tip = (int(hand[4].x * width), int(hand[4].y * height))
        palm_length = math.hypot(
            (hand[9].x - hand[0].x) * width,
            (hand[9].y - hand[0].y) * height,
        )
        stage_targets = [
            (palm_center, max(8, int(palm_length * ratio)))
            for ratio in self.THUMB_STAGE_RADIUS_RATIOS
        ]

        target_center, target_radius = stage_targets[self.thumb_stage]
        thumb_distance = math.hypot(
            thumb_tip[0] - target_center[0],
            thumb_tip[1] - target_center[1],
        )
        thumb_in_target = palm_length > 0 and thumb_distance <= target_radius
        target_color = (40, 235, 190) if thumb_in_target else (255, 190, 40)

        if thumb_in_target:
            self.thumb_in_palm_frames += 1
        else:
            self.thumb_in_palm_frames = 0

        for index, (center, radius) in enumerate(stage_targets):
            if index < self.thumb_stage:
                color = (40, 235, 190)
            elif index == self.thumb_stage:
                color = target_color
            else:
                color = (155, 155, 155)
            cv2.circle(frame_rgb, center, radius, color, 3)

        cv2.line(frame_rgb, thumb_tip, target_center, target_color, 2)
        cv2.circle(frame_rgb, thumb_tip, 8, target_color, cv2.FILLED)

        if self.thumb_in_palm_frames >= self.STAGE_HOLD_FRAMES:
            if self.thumb_stage < len(stage_targets) - 1:
                self.thumb_stage += 1
                self.thumb_in_palm_frames = 0
            else:
                self.active = False
                return "Start again"

        return "Cancel positioning"
