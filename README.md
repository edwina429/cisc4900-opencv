# Hand Stretch Guide

A desktop application that uses a webcam to track hand landmarks and guide two
hand exercises: Thumb Flex and Finger Fan Stretch.

## Features

- Tracks hand landmarks with MediaPipe.
- Shows visual markers for each exercise.
- Lets users adjust the Finger Fan spread threshold.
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

- Choose **Thumb Flex** or **Finger Fan Stretch** to start an exercise.
- Adjust the Finger Fan spread slider to change how far apart the fingertips
  must be relative to the knuckles.
- Choose the corresponding **Example Video** button to view a demonstration.
- Use the **Zoom** slider to adjust the camera preview.
- Select the circular **?** button to open the editable usage information.

## Saved data

Completion totals are stored in `data/stretch_counts.json`. The app creates or
updates this file as exercises are completed. It is intentionally excluded
from Git so personal totals are not committed.

## Project layout

```text
.
├── main.py
├── stretches/
│   ├── finger_fan.py
│   └── prayer_stretch.py
├── resources/
│   ├── models/hand_landmarker.task
│   ├── styles/app.qss
│   └── videos/stretch-example.mp4
├── data/
├── deprecated/             # Local archive; excluded from Git
├── requirements.txt
└── README.md
```

`deprecated/` contains older prototypes, notes, and assets kept for local
reference. It is not part of the maintained application and is ignored by Git.

## Validation

To check Python syntax:

```bash
python -m py_compile main.py stretches/*.py
```

## Troubleshooting

- **Camera preview is blank:** Check the system's camera privacy settings and
  confirm another application is not using the camera.
- **Hand tracking does not initialize:** Confirm
  `resources/models/hand_landmarker.task` exists.
- **Example video does not play:** Confirm
  `resources/videos/stretch-example.mp4` exists and that the Qt multimedia
  plugins installed with PySide6 are available.
