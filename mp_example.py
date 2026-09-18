import mediapipe as mp
import numpy
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import cv2 as cv

base_opt = mp.tasks.BaseOptions

hand_landmarker = vision.HandLandmarker


hand_landmarker_opts = vision.HandLandmarkerOptions


vision_running_mode = vision.RunningMode




opts = hand_landmarker_opts(
    base_options = base_opt(model_asset_path = "/Users/zus/Documents/school/cisc4900/resources/hand_landmarker.task"),
    running_mode=vision_running_mode.VIDEO
)

hand_landmarker = vision.HandLandmarker.create_from_options(opts)

video_cap = cv.VideoCapture(0)
video_fps = video_cap.get(cv.CAP_PROP_FPS)


if not video_cap.isOpened():
    print("Cannot open camera")
    exit()

while True:

    ret, frame  = video_cap.read()

    if not ret:
        print("cant get video")
        break

    grey = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)

    # print(video_cap.get(cv.CAP_PROP_FPS))

    cv.imshow('frame', grey)

    time = int(0 * 1000 / video_fps)

    mp_image = mp.Image(mp.ImageFormat.SRGB, data=grey)

    hand_landmarker_res = hand_landmarker.detect_for_video(mp_image, time)

    if cv.waitKey(1) == ord('q'):
        break


print(video_fps)


