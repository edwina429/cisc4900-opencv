import json
import sys
from pathlib import Path
import cv2
import mediapipe as mp
from PySide6.QtCore import QTimer, Qt, QUrl
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import ( QApplication, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPushButton, QSlider, QStackedLayout, QStackedWidget, QVBoxLayout, QWidget,)
from mediapipe.tasks.python import vision

from stretches import FingerFanStretch, ThumbFlexStretch


class CameraWindow(QMainWindow):
    ACTION_BUTTON_SIZE = (250, 60)
    ZOOM_PERCENT_SCALE = 100
    MIN_ZOOM_PERCENT = 100
    MAX_ZOOM_PERCENT = 800
    DEFAULT_ZOOM_PERCENT = 125
    ZOOM_STEP_PERCENT = 25
    ZOOM_SLIDER_SIZE = (260, 44)
    MIN_ZOOM_FACTOR = MIN_ZOOM_PERCENT / ZOOM_PERCENT_SCALE
    HELP_TEXT = "This is an app to practice hand stretches for pain relief. To use the app, " \
    "pick a stretch you'd like to practice and try to complete the stretch to increment your total number of completed stretches. " \
    "If you'd like to see how the stretch is done, play the example video provided." \

    def __init__(self):
        super().__init__()

        self.setMinimumSize(800, 600)
        self.resize(1100, 760)

        resources = Path(__file__).resolve().parent / "resources"
        model_path = resources / "models" / "hand_landmarker.task"
        options = vision.HandLandmarkerOptions( base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path)), running_mode=vision.RunningMode.VIDEO, num_hands=1,)

        self.hand_landmarker = vision.HandLandmarker.create_from_options(options)
        self.timestamp_ms = 0
        self.thumb_flex_stretch = ThumbFlexStretch()
        self.finger_fan_stretch = FingerFanStretch()
        self.stretch_counts_path = ( Path(__file__).resolve().parent / "data" / "stretch_counts.json")
        self.stretch_counts = self._load_stretch_counts()
        self.thumb_flex_stretch.set_circle_completion_counts( self.stretch_counts["circle_1"], self.stretch_counts["circle_2"])
        self.zoom_factor = (
            self.DEFAULT_ZOOM_PERCENT / self.ZOOM_PERCENT_SCALE
        )

        self.setWindowTitle("Hand Stretch Guide")
        self.screen_stack = QStackedWidget()
        self.setCentralWidget(self.screen_stack)

        self.welcome_screen = QWidget()
        self.welcome_screen.setObjectName("introScreen")
        welcome_layout = QVBoxLayout(self.welcome_screen)
        welcome_layout.setContentsMargins(48, 40, 48, 40)
        welcome_layout.addStretch(1)

        welcome_title = QLabel("Welcome to Hand Stretch Guide")
        welcome_title.setObjectName("introTitle")
        welcome_title.setAlignment(Qt.AlignCenter)
        welcome_layout.addWidget(welcome_title)

        welcome_description = QLabel(
            "Practice guided hand stretches with live camera feedback.\n\n"
            "Thumb Flex guides your thumb toward two targets inside your palm.\n"
            "Finger Fan checks the gap between your index finger and pinky.\n\n"
            "Completed stretches are counted and saved on this device."
        )
        welcome_description.setObjectName("introDescription")
        welcome_description.setAlignment(Qt.AlignCenter)
        welcome_description.setWordWrap(True)
        welcome_description.setMaximumWidth(900)
        welcome_layout.addWidget(welcome_description, 0, Qt.AlignHCenter)

        camera_note = QLabel("Camera tracking starts after you continue.")
        camera_note.setObjectName("introNote")
        camera_note.setAlignment(Qt.AlignCenter)
        welcome_layout.addWidget(camera_note)

        self.continue_button = QPushButton("Continue")
        self.continue_button.setObjectName("continueButton")
        self.continue_button.setFixedSize(230, 60)
        self.continue_button.setFocusPolicy(Qt.TabFocus)
        self.continue_button.setAccessibleName("Continue to Hand Stretch Guide")
        welcome_layout.addWidget(self.continue_button, 0, Qt.AlignHCenter)
        welcome_layout.addStretch(1)

        self.container = QWidget()
        self.container.setObjectName("centralWidget")
        self.layout = QVBoxLayout(self.container)
        self.layout.setContentsMargins(8, 8, 8, 8)
        self.layout.setSpacing(8)
        self.screen_stack.addWidget(self.welcome_screen)
        self.screen_stack.addWidget(self.container)
        self.screen_stack.setCurrentWidget(self.welcome_screen)

        self.thumb_flex_button = QPushButton("Thumb Flex")
        self.finger_fan_button = QPushButton("Finger Fan Stretch")
        self.thumb_flex_video_button = QPushButton("Example Video")
        self.finger_fan_video_button = QPushButton("Example Video")
        for button in (
            self.thumb_flex_button,
            self.finger_fan_button,
            self.thumb_flex_video_button,
            self.finger_fan_video_button,
        ):
            button.setFixedSize(*self.ACTION_BUTTON_SIZE)
            button.setFocusPolicy(Qt.TabFocus)
        self.thumb_flex_video_button.setAccessibleName("Play Thumb Flex example video")
        self.finger_fan_video_button.setAccessibleName("Play Finger Fan example video")
        self.help_button = QPushButton("?")
        self.help_button.setObjectName("helpButton")
        self.help_button.setFixedSize(46, 46)
        self.help_button.setFocusPolicy(Qt.TabFocus)
        self.help_button.setAccessibleName("Help")
        self.help_button.setToolTip("How to use the app")

        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setRange( self.MIN_ZOOM_PERCENT, self.MAX_ZOOM_PERCENT,)
        self.zoom_slider.setSingleStep(self.ZOOM_STEP_PERCENT)
        self.zoom_slider.setValue( int(self.zoom_factor * self.ZOOM_PERCENT_SCALE))
        self.zoom_slider.setFixedSize(*self.ZOOM_SLIDER_SIZE)
        self.zoom_slider.setFocusPolicy(Qt.TabFocus)
        self.zoom_slider.setAccessibleName("Camera zoom")
        self.zoom_slider.setAccessibleDescription("Adjust the camera preview zoom level")
        self.zoom_slider.valueChanged.connect(self.set_zoom)

        self.finger_fan_threshold_controls = QWidget()
        threshold_layout = QVBoxLayout(self.finger_fan_threshold_controls)
        threshold_layout.setContentsMargins(0, 0, 0, 0)
        threshold_layout.setSpacing(2)
        self.finger_fan_threshold_label = QLabel()
        threshold_layout.addWidget(self.finger_fan_threshold_label)
        self.finger_fan_threshold_slider = QSlider(Qt.Horizontal)
        self.finger_fan_threshold_slider.setRange(
            int(FingerFanStretch.MIN_SPREAD_RATIO * 100),
            int(FingerFanStretch.MAX_SPREAD_RATIO * 100),
        )
        self.finger_fan_threshold_slider.setSingleStep(5)
        self.finger_fan_threshold_slider.setPageStep(10)
        self.finger_fan_threshold_slider.setValue(
            int(FingerFanStretch.DEFAULT_SPREAD_RATIO * 100)
        )
        self.finger_fan_threshold_slider.setFixedWidth(220)
        self.finger_fan_threshold_slider.setFixedHeight(44)
        self.finger_fan_threshold_slider.setFocusPolicy(Qt.TabFocus)
        self.finger_fan_threshold_slider.setAccessibleName("Finger Fan spread threshold")
        self.finger_fan_threshold_slider.setAccessibleDescription(
            "Adjust how far the index finger and pinky must spread"
        )
        self.finger_fan_threshold_slider.setToolTip(
            "Lower values require less finger spread; higher values require more."
        )
        self.finger_fan_threshold_slider.valueChanged.connect(
            self.set_finger_fan_threshold
        )
        threshold_layout.addWidget(self.finger_fan_threshold_slider)
        self.finger_fan_threshold_controls.hide()
        self.set_finger_fan_threshold(
            self.finger_fan_threshold_slider.value()
        )

        self.preview_status = QLabel("")
        self.preview_status.hide()

        self.video_layer = QWidget()
        self.video_layer.setObjectName("videoLayer")
        self.video_stack = QStackedLayout(self.video_layer)

        self.label = QLabel()
        self.label.setObjectName("cameraView")
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setMinimumSize(640, 480)

        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumSize(640, 480)
        self.video_stack.addWidget(self.label)
        self.video_stack.addWidget(self.video_widget)
        self.video_stack.setCurrentWidget(self.label)

        self.layout.addWidget(self.video_layer, 1)

        controls = QWidget()
        controls_layout = QHBoxLayout(controls)
        controls_layout.setContentsMargins(0, 0, 0, 0)
        controls_layout.setSpacing(8)
        stretch_rows = QVBoxLayout()
        stretch_rows.setContentsMargins(0, 0, 0, 0)
        stretch_rows.setSpacing(4)

        thumb_flex_row = QHBoxLayout()
        thumb_flex_row.setContentsMargins(0, 0, 0, 0)
        thumb_flex_row.setSpacing(8)
        thumb_flex_row.addWidget(self.thumb_flex_button)
        thumb_flex_row.addWidget(self.thumb_flex_video_button)
        self.thumb_flex_counts_label = QLabel()
        self.thumb_flex_counts_label.setObjectName("scoreLabel")
        self.thumb_flex_counts_label.setAlignment(
            Qt.AlignCenter | Qt.AlignVCenter
        )
        thumb_flex_row.addWidget(self.thumb_flex_counts_label, 1)
        stretch_rows.addLayout(thumb_flex_row)

        finger_fan_row = QHBoxLayout()
        finger_fan_row.setContentsMargins(0, 0, 0, 0)
        finger_fan_row.setSpacing(8)
        finger_fan_row.addWidget(self.finger_fan_button)
        finger_fan_row.addWidget(self.finger_fan_video_button)
        self.finger_fan_counts_label = QLabel()
        self.finger_fan_counts_label.setObjectName("scoreLabel")
        self.finger_fan_counts_label.setAlignment(
            Qt.AlignCenter | Qt.AlignVCenter
        )
        finger_fan_row.addWidget(self.finger_fan_counts_label, 1)
        stretch_rows.addLayout(finger_fan_row)
        self._update_stretch_count_labels()

        controls_layout.addLayout(stretch_rows, 1)
        controls_layout.addWidget(self.finger_fan_threshold_controls)
        controls_layout.addStretch(1)
        zoom_controls = QWidget()
        zoom_layout = QVBoxLayout(zoom_controls)
        zoom_layout.setContentsMargins(0, 0, 0, 0)
        zoom_layout.setSpacing(2)
        self.zoom_label = QLabel("Zoom")
        zoom_layout.addWidget(self.zoom_label)
        zoom_layout.addWidget(self.zoom_slider)
        right_controls = QWidget()
        right_layout = QVBoxLayout(right_controls)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(4)
        right_layout.addWidget(zoom_controls)
        right_layout.addWidget(self.help_button, 0, Qt.AlignRight)
        controls_layout.addWidget(right_controls)
        self.layout.addWidget(controls)

        self.setTabOrder(self.continue_button, self.thumb_flex_button)
        self.setTabOrder(self.thumb_flex_button, self.thumb_flex_video_button)
        self.setTabOrder(
            self.thumb_flex_video_button,
            self.finger_fan_button,
        )
        self.setTabOrder(self.finger_fan_button, self.finger_fan_video_button)
        self.setTabOrder(
            self.finger_fan_video_button,
            self.finger_fan_threshold_slider,
        )
        self.setTabOrder(
            self.finger_fan_threshold_slider,
            self.zoom_slider,
        )
        self.setTabOrder(self.zoom_slider, self.help_button)

        self.thumb_flex_button.clicked.connect(self.toggle_thumb_flex)
        self.finger_fan_button.clicked.connect(self.toggle_finger_fan)
        self.thumb_flex_video_button.clicked.connect(self.play_thumb_flex_video)
        self.finger_fan_video_button.clicked.connect(self.play_finger_fan_video)
        self.help_button.clicked.connect(self.show_help)
        self.audio_output = QAudioOutput(self)
        self.video_player = QMediaPlayer(self)
        self.video_player.setAudioOutput(self.audio_output)
        self.video_player.setVideoOutput(self.video_widget)
        self.video_player.errorOccurred.connect(self.show_video_error)
        self.video_mode = False

        self.cap = None

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)
        self.continue_button.clicked.connect(self.continue_to_app)
        self.continue_button.setFocus()

    def continue_to_app(self):
        if self.cap is None:
            self.cap = cv2.VideoCapture(0)
        self.screen_stack.setCurrentWidget(self.container)
        self.thumb_flex_button.setFocus()
        self.timer.start(30)

    def focusNextPrevChild(self, next):
        if self.screen_stack.currentWidget() is self.welcome_screen:
            controls = [self.continue_button]
        else:
            controls = [
                self.thumb_flex_button,
                self.thumb_flex_video_button,
                self.finger_fan_button,
                self.finger_fan_video_button,
            ]
            if self.finger_fan_threshold_controls.isVisible():
                controls.append(self.finger_fan_threshold_slider)
            controls.extend((self.zoom_slider, self.help_button))

        visible_controls = [
            control
            for control in controls
            if not control.isHidden()
            and control.isEnabled()
            and control.focusPolicy() != Qt.NoFocus
        ]
        if not visible_controls:
            return True

        focused = self.focusWidget()
        if focused not in visible_controls:
            target = visible_controls[0] if next else visible_controls[-1]
        else:
            index = visible_controls.index(focused)
            target_index = (index + (1 if next else -1)) % len(visible_controls)
            target = visible_controls[target_index]

        target.setFocus(Qt.TabFocusReason)
        return True

    def set_zoom(self, value):
        self.zoom_factor = value / self.ZOOM_PERCENT_SCALE

    def set_finger_fan_threshold(self, value):
        spread_ratio = value / 100
        self.finger_fan_stretch.minimum_spread_ratio = spread_ratio
        self.finger_fan_threshold_label.setText(
            f"Required spread: {spread_ratio:.2f}x"
        )

    def show_video_error(self, _error, error_string):
        QMessageBox.warning(self, "Video playback error", error_string)

    def show_help(self):
        dialog = QMessageBox(self)
        dialog.setWindowTitle("How to use the app")
        dialog.setIcon(QMessageBox.Information)
        dialog.setText(self.HELP_TEXT)
        reset_button = dialog.addButton(
            "Reset Scores",
            QMessageBox.DestructiveRole,
        )
        dialog.addButton(QMessageBox.Close)
        dialog.exec()
        if dialog.clickedButton() is reset_button:
            self.reset_stretch_counts()

    def reset_stretch_counts(self):
        self.stretch_counts = { "circle_1": 0, "circle_2": 0, "finger_fan": 0, }
        self.thumb_flex_stretch.set_circle_completion_counts(0, 0)
        self._update_stretch_count_labels()
        self._save_stretch_counts()

    def _load_stretch_counts(self):
        counts = {"circle_1": 0, "circle_2": 0, "finger_fan": 0}
        if not self.stretch_counts_path.exists():
            return counts

        try:
            data = json.loads(
                self.stretch_counts_path.read_text(encoding="utf-8")
            )
            if not isinstance(data, dict):
                raise ValueError("The JSON root must be an object.")
            legacy_thumb_flex_count = data.get("prayer", 0)
            if (
                type(legacy_thumb_flex_count) is not int
                or legacy_thumb_flex_count < 0
            ):
                raise ValueError(
                    "The legacy Thumb Flex count must be a non-negative integer."
                )
            for name in counts:
                default = (
                    legacy_thumb_flex_count
                    if name in ("circle_1", "circle_2")
                    else 0
                )
                value = data.get(name, default)
                if type(value) is not int or value < 0:
                    raise ValueError(
                        f"The '{name}' count must be a non-negative integer."
                    )
                counts[name] = value
        except (OSError, ValueError) as error:
            QMessageBox.warning( self, "Could not load stretch counts", f"Counts will start at zero. Check " f"{self.stretch_counts_path}.\n\n{error}",)
            return {"circle_1": 0, "circle_2": 0, "finger_fan": 0}
        return counts

    def _save_stretch_counts(self):
        try:
            self.stretch_counts_path.parent.mkdir(parents=True, exist_ok=True)
            self.stretch_counts_path.write_text(
                json.dumps(self.stretch_counts, indent=2) + "\n",
                encoding="utf-8",
            )
        except OSError as error:
            QMessageBox.warning( self, "Could not save stretch counts", f"Counts are updated for this session, but could not be " f"saved to {self.stretch_counts_path}.\n\n{error}")

    def _update_stretch_count_labels(self):
        self.thumb_flex_counts_label.setText(
            f"Outer: {self.stretch_counts['circle_1']}  |  "
            f"Inner: {self.stretch_counts['circle_2']}"
        )
        self.finger_fan_counts_label.setText(
            f"Completed: {self.stretch_counts['finger_fan']}"
        )

    def _record_stretch_completion(self, stretch_name):
        self.stretch_counts[stretch_name] += 1
        if stretch_name in ("circle_1", "circle_2"):
            self.thumb_flex_stretch.set_circle_completion_counts(
                self.stretch_counts["circle_1"],
                self.stretch_counts["circle_2"],
            )
        self._update_stretch_count_labels()
        self._save_stretch_counts()

    def set_video_button_text(self, text):
        self.thumb_flex_video_button.setText(text)
        self.finger_fan_video_button.setText(text)

    def play_thumb_flex_video(self):
        self.play_video("stretch-example.mp4")

    def play_finger_fan_video(self):
        self.play_video("stretch-example-1.mp4")

    def _reset_stretches(self):
        self.thumb_flex_stretch.reset()
        self.finger_fan_stretch.reset()
        self.thumb_flex_button.setText("Thumb Flex")
        self.finger_fan_button.setText("Finger Fan Stretch")
        self.finger_fan_threshold_controls.hide()

    def toggle_thumb_flex(self):
        if self.thumb_flex_stretch.active:
            button_text = self.thumb_flex_stretch.cancel()
        else:
            self._reset_stretches()
            button_text = self.thumb_flex_stretch.start()
        self.thumb_flex_button.setText(button_text)
        self.preview_status.clear()

    def toggle_finger_fan(self):
        if self.finger_fan_stretch.active:
            button_text = self.finger_fan_stretch.cancel()
            self.finger_fan_threshold_controls.hide()
        else:
            self._reset_stretches()
            button_text = self.finger_fan_stretch.start()
            self.finger_fan_threshold_controls.show()
        self.finger_fan_button.setText(button_text)
        self.preview_status.clear()

    def play_video(self, video_filename):
        if self.video_mode:
            self.video_player.stop()
            self.video_stack.setCurrentWidget(self.label)
            self.video_mode = False
            self.set_video_button_text("Play Video")
            self.preview_status.clear()
            return

        video_path = ( Path(__file__).resolve().parent / "resources" / "videos" / video_filename)
        if not video_path.is_file():
            QMessageBox.warning( self, "Video not found", f"Could not find the video file:\n{video_path}",)
            return

        self._reset_stretches()
        self.video_player.setSource(QUrl.fromLocalFile(str(video_path)))
        self.video_stack.setCurrentWidget(self.video_widget)
        self.video_mode = True
        self.set_video_button_text("Return to Camera")
        self.preview_status.setText("VIDEO")
        self.video_player.setPosition(0)
        self.video_player.play()

    def draw_preview_messages(self, frame_rgb):
        height = frame_rgb.shape[0]
        status = self.preview_status.text()
        if not status:
            return

        panel_height = 28
        top = max(0, height - panel_height)
        panel = frame_rgb[top:height].copy()
        dark_panel = panel.copy()
        dark_panel[:] = (0, 0, 0)
        panel[:] = cv2.addWeighted( panel, 0.25, dark_panel, 0.75, 0,)
        frame_rgb[top:height] = panel

        cv2.putText( frame_rgb, status, (16, top + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (40, 235, 190), 1, cv2.LINE_AA,)


    def crop_to_zoom(self, frame):
        if self.zoom_factor <= self.MIN_ZOOM_FACTOR:
            return frame

        frame_height, frame_width = frame.shape[:2]
        crop_width = int(frame_width / self.zoom_factor)
        crop_height = int(frame_height / self.zoom_factor)
        left = (frame_width - crop_width) // 2
        top = (frame_height - crop_height) // 2
        return frame[ top:top + crop_height, left:left + crop_width].copy()

    def detect_hands(self, frame_rgb):
        mp_image = mp.Image(mp.ImageFormat.SRGB, data=frame_rgb)
        result = self.hand_landmarker.detect_for_video( mp_image, self.timestamp_ms)
        self.timestamp_ms += 30
        return result.hand_landmarks

    def draw_activity_tint(self, frame_rgb):
        if not ( self.thumb_flex_stretch.active or self.finger_fan_stretch.active):
            return

        height, width = frame_rgb.shape[:2]
        red_overlay = frame_rgb.copy()
        cv2.rectangle( red_overlay, (0, 0), (width - 1, height - 1), (255, 25, 35), cv2.FILLED,)
        frame_rgb[:] = cv2.addWeighted( red_overlay, 0.20, frame_rgb, 0.80, 0,)

    @staticmethod
    def draw_hand_landmarks(frame_rgb, hands):
        for hand in hands:
            vision.drawing_utils.draw_landmarks( image=frame_rgb, landmark_list=hand, connections=vision.HandLandmarksConnections.HAND_CONNECTIONS, landmark_drawing_spec=( vision.drawing_styles.get_default_hand_landmarks_style()),
                connection_drawing_spec=( vision.drawing_styles.get_default_hand_connections_style()),)

    def show_frame(self, frame_rgb):
        self.draw_preview_messages(frame_rgb)
        height, width, channels = frame_rgb.shape
        image = QImage( frame_rgb.data, width, height, channels * width, QImage.Format_RGB888,)
        pixmap = QPixmap.fromImage(image)
        self.label.setPixmap( pixmap.scaled( self.label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation,))

    def update_frame(self):
        if self.cap is None or self.video_mode:
            return

        ret, frame = self.cap.read()
        if not ret:
            return

        frame = self.crop_to_zoom(frame)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        hands = self.detect_hands(frame_rgb)
        hand = hands[0] if hands else None

        self.draw_activity_tint(frame_rgb)
        self.draw_hand_landmarks(frame_rgb, hands)
        if self.thumb_flex_stretch.active:
            previous_stage = self.thumb_flex_stretch.thumb_stage
            was_active = self.thumb_flex_stretch.active
            button_text = self.thumb_flex_stretch.process_frame(frame_rgb, hand)
            self.thumb_flex_button.setText(button_text)
            if previous_stage == 0 and self.thumb_flex_stretch.thumb_stage == 1:
                self._record_stretch_completion("circle_1")
            if was_active and not self.thumb_flex_stretch.active:
                self._record_stretch_completion("circle_2")
        elif self.finger_fan_stretch.active:
            was_active = self.finger_fan_stretch.active
            button_text = self.finger_fan_stretch.process_frame(frame_rgb, hand)
            self.finger_fan_button.setText(button_text)
            if was_active and not self.finger_fan_stretch.active:
                self._record_stretch_completion("finger_fan")
            if not self.finger_fan_stretch.active:
                self.finger_fan_threshold_controls.hide()
        self.show_frame(frame_rgb)

    def closeEvent(self, event):
        if self.cap is not None:
            self.cap.release()
        self.hand_landmarker.close()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    stylesheet_path = ( Path(__file__).resolve().parent / "resources" / "styles" / "app.qss")
    app.setStyleSheet(stylesheet_path.read_text(encoding="utf-8"))
    window = CameraWindow()
    window.showMaximized()
    sys.exit(app.exec())

