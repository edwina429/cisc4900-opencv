import mediapipe as mp
import numpy
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import cv2 as cv

base_opt = mp.tasks.BaseOptions
hand_landmarker = vision.HandLandmarker
hand_landmarker_opts = vision.HandLandmarkerOptions
vision_running_mode = vision.RunningMode


hand_marker_dict = {
    0: "wrist",
    1: "thumb_cmc",
    2: "thumb_mcp",
    3: "thumb_ip",
    4: "thumb_tip",
    5: "index_finger_mcp",
    6: "index_finger_pip",
    7: "index_finger_dip",
    8: "index_finger_tip",
    9: "middle_finger_mcp",
    10: "middle_finger_pip",
    11: "middle_finger_dip",
    12: "middle_finger_tip",
    13: "ring_finger_mcp",
    14: "ring_finger_pip",
    15: "ring_finger_dip",
    16: "ring_finger_tip",
    17: "pinky_mcp",
    18: "pinky_pip",
    19: "pinky_dip",
    20: "pinky_tip",
}

opts = hand_landmarker_opts(
    base_options = base_opt(model_asset_path = "/Users/zus/Documents/school/cisc4900/resources/hand_landmarker.task"),
    running_mode=vision_running_mode.VIDEO,
    num_hands=2
)

hand_landmarker = vision.HandLandmarker.create_from_options(opts)

video_cap = cv.VideoCapture(0)
video_fps = video_cap.get(cv.CAP_PROP_FPS)

NUM_POINTS = 21


hand_squeeze_overlay = cv.imread("resources/stretch_outlines/hand_squeeze.png")

if not video_cap.isOpened():
    print("Cannot open camera")
    exit()

time = 0 

white_scalar = (255,255,255)
blue_scalar = (50, 164, 217)
stroke_thickness = 2


def debug():
    print(hand_landmarker_res.hand_landmarks)


def draw_line_connections():
    for i in range(NUM_POINTS - 1):
        p_x_0 = int(hand_landmarker_res.hand_landmarks[0][i].x * width)
        p_y_0 = int(hand_landmarker_res.hand_landmarks[0][i].y * height)
        p_x_1 = int(hand_landmarker_res.hand_landmarks[0][i + 1].x * width)
        p_y_1 = int(hand_landmarker_res.hand_landmarks[0][i + 1].y  * height)
        cv.line(
            grey,
            (p_x_0, p_y_0), (p_x_1, p_y_1),
            blue_scalar,
            stroke_thickness
        )

def draw_points():
    for i in range(NUM_POINTS):
        p_x = int(hand_landmarker_res.hand_landmarks[0][i].x * width)
        p_y = int(hand_landmarker_res.hand_landmarks[0][i].y * height)
        print(p_y, p_x)

        txt = f' {p_x:.2f}  ,  {p_y:.2f}  '
        # txt = f'p{i} : {p_x} , {p_y} '

        cv.circle(grey, (p_x, p_y), 1, white_scalar, stroke_thickness)
        # cv.putText(grey, txt, (int(p_x * width) , int(p_y * height)), 0, .4, (0,255,0) ,1)
        # cv.putText(grey, hand_marker_dict[i], (int(p_x * width) , int(p_y * height) - 20), 0, .4, (255,255, 255) ,1)


while True:

    ret, frame  = video_cap.read()

    height, width, _ = frame.shape

    if not ret:
        print("cant get video")
        break

    grey = cv.cvtColor(frame, cv.COLOR_BGR2RGB)

    mp_image = mp.Image(mp.ImageFormat.SRGB, data=grey)

    hand_landmarker_res = hand_landmarker.detect_for_video(mp_image, time)

    if hand_landmarker_res:
        if hand_landmarker_res.hand_landmarks:
            if len(hand_landmarker_res.hand_landmarks[0]) == NUM_POINTS:
                draw_line_connections()
            # debug()
            # break
            draw_points()

    if time < 1000:
        grey = hand_squeeze_overlay

    cv.imshow('frame', grey)

    time += 33
    print(time)


    if cv.waitKey(1) == ord('q'):
        break


# print(hand_landmarker_res.hand_landmarks)
# print(hand_landmarker_res)

print(video_fps)


