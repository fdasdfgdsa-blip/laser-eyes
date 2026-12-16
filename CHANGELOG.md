# Laser Eyes releases

## 2.1.1 · Windows with Lens Link 2.1

[Quick start](README.md#start-here) · [Инструкция на русском](docs/README.ru.md)

- Fixed a black preview when H.264 frames contain padded rows, including 720×480 on some phones. Added a regression test that checks the rendered pixel color.
- Short network stalls now show a paused preview. Virtual output stops on signal loss. Re-enable it after reconnecting.
- The Windows release includes the signed Android 2.1 companion. Existing 2.1 phone installations can stay in place.

### Что исправлено

- На ПК исправлен чёрный экран при передаче H.264 с некоторых телефонов. В частности, проблема воспроизводилась при 720×480.
- При краткой задержке Wi-Fi остаётся последний кадр с пометкой о паузе. После восстановления связи проверь вывод в виртуальную камеру.
- На телефоне достаточно версии 2.1. После обновления ПК сканируй новый QR.

## Lens Link 2.1

- Camera, resolution, aspect and codec menus. The preview fits the actual camera frame without stretching it.
- Scalable QR, link countdown, manual key renewal and alternative Wi-Fi webcam instructions.

## Lens Link 2.0

- H.264 with adaptive bitrate, timestamp-based playback, capture and processing counters, and a JPEG fallback. The capture target is 30 FPS. Actual rates depend on the phone, light, network and PC.
