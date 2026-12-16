# Laser Eyes

[По-русски](docs/README.ru.md) · [Troubleshooting](docs/guide.md) · [Build your own effect](docs/development.md)

Turn a webcam, a phone camera or a video file into a live effects feed on Windows. Aim lasers with your head, mix lightning with a burst of embers, or press **5** for a 17-second show.

![Laser Eyes in preview mode. The demo pilot fires violet beams. Controls for beam style, color, intensity and output size are on the right.](docs/demo.png)

**Try it without a camera.** Laser Eyes starts with an animated pilot. Nothing is sent to a virtual camera until you turn on output. Some effects include bright flashes. Use **Reduce flashes** and lower the intensity before trying the show if needed.

[Download v2.1.1 for Windows with Lens Link 2.1](https://github.com/fdasdfgdsa-blip/laser-eyes/releases/download/v2.1.1/LaserEyes-2.1.1.zip) · [What changed](CHANGELOG.md) · [Android setup](docs/phone.md) · [Privacy and licenses](docs/distribution.md)

## Start here

1. Install [Python 3.11 for 64-bit Windows](https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe) with **Install Now**. Skip this if you already have Python 3.11 x64.
2. [Download LaserEyes-2.1.1.zip](https://github.com/fdasdfgdsa-blip/laser-eyes/releases/download/v2.1.1/LaserEyes-2.1.1.zip). Right-click it, select **Extract All** and open the extracted folder.
3. Double-click **LaserEyes.cmd**. The first run downloads dependencies and tests the installation. Keep the console window open. When you see the pilot, press **Space**.

Next time, open **LaserEyes.cmd** directly. **Demo.cmd** limits the input to the pilot and skips camera enumeration. Use the **RU** or **EN** button to change languages.

## Use your Android phone over Wi-Fi

1. Open **LensLink.cmd** in the extracted release. Put the phone and PC on the same trusted home network. Press **F11** for a larger QR.
2. Scan with the phone camera. Install the included APK from your PC, then return to the phone browser. The Android controls are in Russian.
3. Tap **Подключить к ПК** (Connect to PC), compare the six characters on both screens and tap **Начать** (Start). Allow camera access. Start at 480p, Auto and H.264. Tap **Стоп** to stop.

The release ZIP includes the signed APK. GitHub’s automatic source archives require [building the APK](docs/phone.md#build-from-source) or copying it from the release. You can use a regular webcam without installing anything on a phone.

## Choose a source

| What you have | What to do |
| --- | --- |
| Built-in webcam, USB camera or capture card | Pick it from the top-left list. Use ↻ to refresh the list and return to the pilot. |
| Android over Wi-Fi | Open **LensLink.cmd** and scan the QR code. [Lens Link setup](docs/phone.md) requires a local APK build when starting from source. |
| Other phone apps | Start Iriun Webcam, DroidCam or another DirectShow webcam app. Click ↻ and select the new camera. USB webcam mode also works on supported phones. |
| Local video | Click **File…** and choose an MP4, MOV, MKV, AVI or WebM clip. Playback loops silently. Codec support varies. |
| No camera | Stay in demo mode. You can try every effect and even send the pilot to a call. |

## Send effects to a call or stream

Install [OBS Studio](https://obsproject.com/download) with **OBS Virtual Camera**. Click **Virtual camera** in Laser Eyes. When **OBS LIVE** appears, select **OBS Virtual Camera** as the video source in Discord, Zoom, Teams, a browser or another compatible app. Check the preview there before joining a call.

Only one program should feed OBS Virtual Camera at a time. Leave the virtual camera output in OBS Studio stopped. **Stop output** stops the feed. Switching sources also stops output and clears active effects. Laser Eyes never joins a meeting or changes your microphone.

## Mix effects

| Key | Action |
| --- | --- |
| Space or 1 | Toggle Classic beams, Helix or Eye glow. Choose a color and direction in Beam controls. |
| 2 | Toggle lightning |
| 3 | Trigger a 2.5-second burst with drifting embers |
| 4 | Slow down for up to 3 seconds, then return to live video |
| 5 | Play or stop the show |
| 6 | Toggle Prism, an animated RGB split |
| 0 | Reset effects. Video output stays on. |
| F11 or double-click the preview | Toggle full screen. Esc exits full screen. |
| F1 | Open help |

Shortcuts work while the window has focus. Face tracking follows the largest detected face. Fixed directions work well if you want to keep the beams steady. The **Picture** controls change the base image independently of the effects.

**Resolution.** Source size keeps the input dimensions. The 720p, 1080p and 2160p presets fit the image into the selected size without cropping or stretching. A 640×480 camera at 1080p produces 1440×1080. Upscaling cannot recover missing detail. FPS measures processing in Laser Eyes, not the receiving app.

**Privacy.** Camera frames and face landmarks are processed locally. The app does not record video or audio. Slow motion stores a short frame buffer in memory. Visual preferences are saved locally. Camera selection, file paths and output state are not stored in the app preferences. Other applications can receive frames while virtual output is active.

[Installation help](docs/guide.md) · [Contributing](CONTRIBUTING.md) · [Model and dependencies](docs/development.md#third-party-components)

## License

The original Laser Eyes code and documentation are available under the [MIT License](LICENSE). The [YuNet model notice](LICENSE-YuNet.txt) and each dependency’s own license apply separately. The source archive includes the model. Setup installs Python packages separately under their own licenses.
