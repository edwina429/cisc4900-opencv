import math
import cv2

class FingerFanStretch:
    HOLD_FRAMES = 90
    MIN_SPREAD_RATIO = 1.0
    MAX_SPREAD_RATIO = 2.0
    DEFAULT_SPREAD_RATIO = 1.25
    INDEX_FINGER_MCP_LANDMARK = 5
    PINKY_MCP_LANDMARK = 17
    INDEX_FINGER_TIP_LANDMARK = 8
    PINKY_TIP_LANDMARK = 20
    FANNED_COLOR_RGB = (40, 235, 190)
    NOT_FANNED_COLOR_RGB = (255, 190, 40)
    SPREAD_LINE_THICKNESS = 2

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

        knuckle_span = distance(
            hand[self.INDEX_FINGER_MCP_LANDMARK],
            hand[self.PINKY_MCP_LANDMARK],
        )

        fingertip_span = distance(
            hand[self.INDEX_FINGER_TIP_LANDMARK],
            hand[self.PINKY_TIP_LANDMARK],
        )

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
            int(hand_landmarks[self.INDEX_FINGER_TIP_LANDMARK].x * width),
            int(hand_landmarks[self.INDEX_FINGER_TIP_LANDMARK].y * height),
        )

        pinky_tip = (
            int(hand_landmarks[self.PINKY_TIP_LANDMARK].x * width),
            int(hand_landmarks[self.PINKY_TIP_LANDMARK].y * height),
        )


        spread_color = ( self.FANNED_COLOR_RGB if fingers_fanned else self.NOT_FANNED_COLOR_RGB)

        cv2.line( frame_rgb, index_tip, pinky_tip, spread_color, self.SPREAD_LINE_THICKNESS,)

        if self.hold_frames >= self.HOLD_FRAMES:
            self.active = False
            return "Start again"
        return "Cancel Finger Fan Stretch"
