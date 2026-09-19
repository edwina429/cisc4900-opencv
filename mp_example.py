import mediapipe as mp
import numpy
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import cv2 as cv

base_opt = mp.tasks.BaseOptions

hand_landmarker = vision.HandLandmarker

hand_landmarker_opts = vision.HandLandmarkerOptions

vision_running_mode = vision.RunningMode


o = mp.tasks.vision.ObjectDetector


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

time = 0 

while True:

    ret, frame  = video_cap.read()

    if not ret:
        print("cant get video")
        break

    grey = cv.cvtColor(frame, cv.COLOR_BGR2RGB)

    # print(video_cap.get(cv.CAP_PROP_FPS))

    mp_image = mp.Image(mp.ImageFormat.SRGB, data=grey)

    hand_landmarker_res = hand_landmarker.detect_for_video(mp_image, time)


    if hand_landmarker_res:
        # hand_landmarker_res_len = len(hand_landmarker_res.hand_landmarks[0])
        # print('our len is ', hand_landmarker_res_len)
        # print(hand_landmarker_res)
        if hand_landmarker_res.hand_landmarks:
            for i in range(21):
                p_x = hand_landmarker_res.hand_landmarks[0][i].x
                p_y = hand_landmarker_res.hand_landmarks[0][i].y
                print(p_y, p_x)
                cv.putText(grey, (str(p_x) + str(p_y)), (int(p_x * 100) ,int(p_y * 10)), 0, 5, (0,255,0) ,5)





    cv.imshow('frame', grey)

    time += 33

    # time = int(0 * 1000 / video_fps)

    # draw_points = draw_landmarks_in 

    if cv.waitKey(1) == ord('q'):
        break

print(hand_landmarker_res.hand_landmarks[0])


print(f'len is { hand_landmarker_res_len}')

print(video_fps)


