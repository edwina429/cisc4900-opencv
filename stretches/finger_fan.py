import math
import cv2

class FingerFanStretch:
    HOLD_FRAMES = 90
    MIN_SPREAD_RATIO = 1.0
    MAX_SPREAD_RATIO = 2.0
    DEFAULT_SPREAD_RATIO = 1.25

    def __init__(self):
        self.active = False
        self.hold_frames = 0
        self.minimum_spread_ratio = self.DEFAULT_SPREAD_RATIO

    def reset(self):
        self.active = False
        self.hold_frames = 0

    def start(self):
        self.reset()
        self.active = True
        return "Cancel Finger Fan Stretch"

    def cancel(self):
        self.reset()
        return "Finger Fan Stretch"


    def is_fingers_fanned(self, hand):
        def distance(first, second):
            return math.sqrt(
                (first.x - second.x) ** 2
                + (first.y - second.y) ** 2
                + (first.z - second.z) ** 2
            )

        knuckle_span = distance(hand[5], hand[17])
        fingertip_span = distance(hand[8], hand[20])

        if knuckle_span == 0:
            return False
        spread_ratio = fingertip_span / knuckle_span
        return spread_ratio >= self.minimum_spread_ratio

    def process_frame(self, frame_rgb, hand_landmarks):
        height, width = frame_rgb.shape[:2]
        if hand_landmarks is None:
            self.hold_frames = 0
            return "Cancel Finger Fan Stretch"

        fingers_fanned = self.is_fingers_fanned(hand_landmarks)
        if fingers_fanned:
            self.hold_frames += 1
        else:
            self.hold_frames = 0

        index_tip = (
            int(hand_landmarks[8].x * width),
            int(hand_landmarks[8].y * height),
        )
        pinky_tip = (
            int(hand_landmarks[20].x * width),
            int(hand_landmarks[20].y * height),
        )
        spread_color = (40, 235, 190) if fingers_fanned else (255, 190, 40)
        cv2.line(frame_rgb, index_tip, pinky_tip, spread_color, 2)

        if self.hold_frames >= self.HOLD_FRAMES:
            self.active = False
            return "Start again"
        return "Cancel Finger Fan Stretch"
