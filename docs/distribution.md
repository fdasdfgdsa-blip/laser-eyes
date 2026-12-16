# Distribution, privacy and component notices

[Home](../README.md) · [По-русски](#приватность-и-лицензии)

## What ships

The [MIT license](../LICENSE) applies to the original Laser Eyes and Lens Link source. The Windows ZIP contains the project, the YuNet model and an Android APK built from the included Java sources. GitHub source snapshots omit the APK. The installers fetch Python packages separately. No Python environment, OBS binaries, webcam drivers, keys, or sample recordings ship in the ZIP.

[YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) by Shiqi Yu is included as face.onnx with its [MIT notice](../LICENSE-YuNet.txt). The [upstream file](https://github.com/opencv/opencv_zoo/blob/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx) has SHA-256 `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4`.

## Separately installed components

See [requirements.txt](../requirements.txt) for exact versions. These are upstream license summaries. Retain all applicable notices if you redistribute any package or its bundled native libraries.

| Component | License and scope |
| --- | --- |
| [NumPy](https://github.com/numpy/numpy/blob/main/LICENSE.txt) | BSD-3-Clause and additional bundled notices |
| [opencv-python](https://github.com/opencv/opencv-python#licensing) | OpenCV Apache-2.0, packaging scripts and third-party notices separately |
| [PySide6 Essentials](https://www.qt.io/development/open-source-lgpl-obligations) | LGPLv3 or applicable GPL options for the open-source components. Qt modules have individual terms. |
| [cv2-enumerate-cameras](https://pypi.org/project/cv2-enumerate-cameras/) | MIT |
| [pyvirtualcam](https://github.com/letmaik/pyvirtualcam/blob/main/LICENSE) | GPLv2. Used for virtual output. Review copyleft obligations for any combined distribution. |
| [cryptography](https://cryptography.io/en/latest/) | Apache-2.0 or BSD-3-Clause, plus notices for bundled components |
| [qrcode](https://pypi.org/project/qrcode/) | BSD and upstream notices |
| [PyAV](https://github.com/PyAV-Org/PyAV) | BSD-3-Clause. [FFmpeg](https://ffmpeg.org/legal.html) licensing depends on the build and enabled codecs. |

The Android sender uses platform camera and codec APIs. The PC uses PyAV for H.264 decoding. A test generates synthetic video with libx264. Before shipping a standalone executable or charging for distribution, check the exact libraries, source availability, replacement rights and codec patent requirements for your markets. The MIT grant covers only the original implementation.

## Camera and network

The app tracks landmarks for effects without identifying people. Camera processing runs locally. No microphone permission or audio stream is used. Slow motion keeps a short buffer in memory. Virtual camera output makes frames available to other applications. Only use images you have permission to share.

Lens Link listens on a selected LAN interface. Pairing pages and APK downloads use HTTP. A hostile network can modify this traffic. Use a trusted home network and never forward the port to the internet. Video frames use AES-GCM. Keep the entire QR link private. The link fragment contains a session secret. Automatic expiry rotates the web address only. Manual refresh while idle also replaces the key. Switching away from Lens Link closes the receiver.

## Verify the Android companion

Lens Link 2.1 requires Android 8 or later. It requests CAMERA, INTERNET and WAKE_LOCK. The APK uses a local signing certificate, independent of any store review. A signature check establishes integrity and signer continuity. Install updates from a trusted source with the same signer.

| Lens Link 2.1 | SHA-256 |
| --- | --- |
| APK | `b24cf784f6f3ec6d2b485f7343fdbfbdb87244f527aef82515227406211e07d2` |
| Signing certificate | `b5d3aa015682a29af9b395e2f17f15e90d1c8230fe2a4edc223a1aad95c8b6a1` |

Run `Get-FileHash android/LensLink.apk -Algorithm SHA256` in PowerShell. With Android SDK Build Tools on PATH, run `apksigner verify --verbose --print-certs android/LensLink.apk`. Your own [local build](phone.md#build-from-source) will have a different signer unless you use the same signing key. Never publish the signing key or its password.

## Приватность и лицензии

Код Laser Eyes и Lens Link доступен по MIT. Сохраняй текст лицензии и уведомления об авторстве, включая отдельный файл для модели YuNet. У библиотек свои условия. Перед упаковкой программы вместе с зависимостями проверь GPLv2 для pyvirtualcam, условия Qt и конкретной сборки FFmpeg.

Приложение определяет положение лица для эффектов. Оно не устанавливает личность, не запрашивает микрофон и не записывает видео на диск. Виртуальная камера передаёт изображение другим программам. Убедись, что люди в кадре согласны на показ.

Используй только доверенную домашнюю сеть. Кадры защищены AES-GCM, но страница подключения и APK передаются по HTTP. Не публикуй QR, ссылку или снимок экрана с ними. При утечке останови передачу и нажми **Обновить QR**. Для проверки APK сравни хеш файла и отпечаток сертификата с таблицей выше. Подпись локальная, проверка магазина приложений не проводилась.
