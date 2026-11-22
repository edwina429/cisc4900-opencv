import math

import cv2


class FingerFanStretch:
    HOLD_FRAMES = 90
    MIN_SPREAD_RATIO = 1.0
    MAX_SPREAD_RATIO = 2.0
    DEFAULT_SPREAD_RATIO = 1.25
    FINGER_JOINTS = (
        (5, 6, 7, 8),
        (9, 10, 11, 12),
        (13, 14, 15, 16),
        (17, 18, 19, 20),
    )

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

    @staticmethod
    def detect_finger_extension(hand):
        finger_poses = []

        def joint_angle(first, middle, last):
            first_vector = (
                first.x - middle.x,
                first.y - middle.y,
                first.z - middle.z,
            )
            last_vector = (
                last.x - middle.x,
                last.y - middle.y,
                last.z - middle.z,
            )
            first_length = math.sqrt(sum(value * value for value in first_vector))
            last_length = math.sqrt(sum(value * value for value in last_vector))
            if first_length == 0 or last_length == 0:
                return None
            cosine = sum(
                left * right
                for left, right in zip(first_vector, last_vector)
            ) / (first_length * last_length)
            return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))

        for mcp_index, pip_index, dip_index, tip_index in (
            FingerFanStretch.FINGER_JOINTS
        ):
            pip_angle = joint_angle(
                hand[mcp_index],
                hand[pip_index],
                hand[dip_index],
            )
            dip_angle = joint_angle(
                hand[pip_index],
                hand[dip_index],
                hand[tip_index],
            )
            if pip_angle is None or dip_angle is None:
                finger_poses.append("transition")
            elif pip_angle >= 155 and dip_angle >= 155:
                finger_poses.append("open")
            else:
                finger_poses.append("bent")

        pose = "open" if all(value == "open" for value in finger_poses) else "bent"
        return pose, finger_poses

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

        pose, finger_poses = self.detect_finger_extension(hand_landmarks)
        fingers_fanned = self.is_fingers_fanned(hand_landmarks)
        hand_open = pose == "open"
        correct_pose = hand_open and fingers_fanned
        if correct_pose:
            self.hold_frames += 1
        else:
            self.hold_frames = 0

        for indices, finger_pose in zip(self.FINGER_JOINTS, finger_poses):
            points = [
                (
                    int(hand_landmarks[index].x * width),
                    int(hand_landmarks[index].y * height),
                )
                for index in indices
            ]
            color = (40, 235, 190) if finger_pose == "open" else (255, 190, 40)
            for start, end in zip(points, points[1:]):
                cv2.line(frame_rgb, start, end, color, 3)
            for point in points[1:]:
                cv2.circle(frame_rgb, point, 6, color, cv2.FILLED)
                cv2.circle(frame_rgb, point, 8, (255, 255, 255), 1)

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
