# Development

Windows x64 and CPython 3.11 are the tested environment. Run from the repository root in PowerShell.

~~~powershell
.\Setup.cmd
.\.venv\Scripts\python.exe app.py --demo
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
~~~

To try a camera or a local file, omit --demo. Setup installs pinned packages in .venv, checks dependencies and runs the tests. Check.cmd reruns the tests without downloading packages. Tests use synthetic frames, a temporary two-frame video, an offscreen Qt window and a mock virtual camera.

## Frame path

1. **sources.py** lists DirectShow devices except OBS Virtual Camera, decodes a looping local clip or opens the demo. Tracker runs YuNet on a reduced image and maps five smoothed landmarks back to original pixels. **demo.py** supplies matching synthetic landmarks.
2. **studio.py** owns the capture thread. Each source switch increments a generation number, stops output and clears the pending frame. Frames from an earlier generation cannot be published. The GUI polls only the latest frame.
3. **timeline.py** computes a Mix at a monotonic timestamp. **effects.py** delays both the frame and landmarks for slow motion, composites the active layers and blends with the original. The delay line holds at most 125 frames with a target budget of 128 MiB. High resolutions can shorten the visible delay.
4. **quality.py** applies a color look before rendering and resizes afterwards. The virtual camera adapter uses BGR and pads odd dimensions by one pixel if needed.
5. **app.py** builds a PySide6 window. User preferences use QSettings under LaserEyes/Studio. Source names, media paths, activation state and frames are excluded.

## Lens Link and regression tests

Android uses Camera2 and MediaCodec for H.264 or Camera1 for the JPEG fallback. The receiver in phone.py serves the local pairing page and APK, authenticates incoming frames with AES-GCM, then decodes and schedules them by capture time. The Qt preview makes padded rows contiguous before display. Test with 720×480 as well as 1280×720. After a short stall the last frame should remain visible with a pause label. Check virtual output separately after recovery.

Run the Android geometry tests from PowerShell with a JDK. The Android SDK is only needed for [building the APK](phone.md#build-from-source).

~~~powershell
javac -encoding UTF-8 -d android/build/tests android/CaptureProfile.java tests/CaptureProfileTest.java
java -cp android/build/tests studio.lasereyes.link.CaptureProfileTest
~~~

Before distributing a build, check [component notices and signing](distribution.md). Keep android/build local.

## Add an effect

For a first experiment, add a fourth beam style. Add matching Russian and English entries in Window.build, extend the style count in restore_preferences, then implement the new style in effects.lasers. Draw into the existing grayscale mask to reuse glow and intensity. Use elapsed seconds for motion. Never assume a fixed FPS.

For an independent layer, add timing to Mix.at and Mix.toggle, pass the active start time through Studio.process and draw inside Effects.render before the final blend. Update the button key mapping, both help strings, both READMEs and tests. Verify zero intensity, missing landmarks, reset and the low-flash option. Keep file access and downloads out of the rendering loop.

## Manual release checks

- Extract a clean ZIP to a path containing spaces, launch Demo.cmd, toggle all effects and change languages.
- Open LaserEyes.cmd, try an available camera and a local file, then switch back to demo. Output must stay off.
- In an isolated preview, test OBS Virtual Camera with the pilot, switch output sizes and confirm that selecting a new input stops transmission.
- Check keyboard controls, high DPI and window resizing. Never include a real camera frame or local user path in a screenshot.

## Third-party components

The bundled [YuNet model](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) by Shiqi Yu is face_detection_yunet_2023mar.onnx renamed to face.onnx. Its [MIT notice](../LICENSE-YuNet.txt) covers the model. The SHA-256 digest is checked by tests/test_app.py.

[NumPy](https://pypi.org/project/numpy/), [OpenCV](https://pypi.org/project/opencv-python/), [PySide6 Essentials](https://pypi.org/project/PySide6-Essentials/), [cv2-enumerate-cameras](https://pypi.org/project/cv2-enumerate-cameras/) and [pyvirtualcam](https://pypi.org/project/pyvirtualcam/) are installed separately. See the packages for their licenses. OBS Studio and phone webcam drivers are separate installations.
