# Hand Stretch Guide

A desktop application that uses a webcam to track hand landmarks and guide two
hand exercises: Thumb Flex and Finger Fan Stretch.

## Features

- Tracks hand landmarks with MediaPipe.
- Shows two progressive Thumb Flex targets that shrink by 5% each time their
  corresponding circle is completed, down to half their starting size.
- Counts reaching each Thumb Flex circle separately.
- Lets users adjust the minimum index-to-pinky gap for Finger Fan Stretch.
- Plays example video in the application window.
- Saves completed stretch totals between launches.

## Requirements

- Python 3.9 or newer
- A webcam
- The packages listed in `requirements.txt`

## Setup

Create and activate a virtual environment from the project root.

macOS and Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

Install the dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Run

From the project root:

```bash
python main.py
```

Allow camera access if the operating system asks for permission.

## Using the app

- Read the welcome screen and select **Continue** to start camera tracking.
- Choose **Thumb Flex** or **Finger Fan Stretch** to start an exercise.
- Adjust the Finger Fan spread slider to change how far apart the index and
  pinky fingertips must be relative to the knuckle span.
- Choose the corresponding **Example Video** button to view a demonstration.
- Use the **Zoom** slider to adjust the camera preview.
- Select the circular **?** button to view help or reset all saved scores.

## Saved data

Circle 1, Circle 2, and Finger Fan totals are stored in
`data/stretch_counts.json`. Circle 1 increments after holding the outer target;
Circle 2 increments after holding the inner target. The app creates or updates
this file as targets are reached. It is intentionally excluded from Git so
personal totals are not committed. Existing Thumb Flex totals are used to seed
both circle counts when upgrading from the previous data format.

## Project layout

```text
.
├── main.py
├── stretches/
│   ├── finger_fan.py
│   └── thumb_flex.py
├── tests/
│   ├── test_app_counts.py
│   └── test_stretches.py
├── resources/
│   ├── models/hand_landmarker.task
│   ├── styles/app.qss
│   └── videos/
│       ├── stretch-example.mp4
│       └── stretch-example-1.mp4
├── data/
├── deprecated/             # Local archive; excluded from Git
├── requirements.txt
└── README.md
```

`deprecated/` contains older prototypes, notes, and assets kept for local
reference. It is not part of the maintained application and is ignored by Git.

## Testing

Run the automated test suite from the project root:

```bash
python -m unittest discover -s tests -v
```

The unit tests use synthetic hand landmarks and image frames, so they do not
need a physical camera. They check Finger Fan fingertip-gap detection, its
adjustable spread threshold, hold/reset behavior, and Thumb Flex circle sizing,
stage progression, and completion.

The integration test runs the app's camera-frame update path with a mocked
camera and hand detector. It verifies that reaching each circle increments its
displayed total once and persists the totals to JSON, including migration from
the previous saved-count format.

Also check Python syntax with:

```bash
python -m py_compile main.py stretches/*.py tests/*.py
```

### Manual system and user-acceptance checks

These checks require a real camera and should be performed before release; they
are not covered by the automated suite:

1. Launch the app, allow camera access, and confirm the preview and hand
   landmarks appear.
2. Try both stretches, including cancelling and switching between them.
3. Adjust the Finger Fan spread slider and confirm the completion threshold
   changes.
4. Complete each exercise, verify the displayed totals increase, restart the
   app, and verify totals persist.
5. Play each example video and return to the camera.
6. Ask users with different hand sizes and mobility needs to try the controls
   and confirm the markers and threshold adjustment are usable.

## Troubleshooting

- **Camera preview is blank:** Check the system's camera privacy settings and
  confirm another application is not using the camera.
- **Hand tracking does not initialize:** Confirm
  `resources/models/hand_landmarker.task` exists.
- **Example video does not play:** Confirm both example files exist in
  `resources/videos/` and that the Qt multimedia plugins installed with PySide6
  are available.
