# Troubleshooting

[По-русски](#помощь) · [Home](../README.md)

| Symptom | Try this |
| --- | --- |
| Setup cannot find Python | Install [Python 3.11 x64](https://www.python.org/downloads/release/python-3119/) with the Python Launcher, then reopen Setup.cmd. |
| A black window shows an error | Extract the whole ZIP to a writable folder and run Setup.cmd with internet access. Check.cmd runs the tests again and leaves the results visible. |
| Android shows video but the PC is black | Use the [2.1.1 desktop release](../README.md#start-here). Scan its QR again. Check [phone setup](phone.md) if the PC keeps waiting. |
| I only see the pilot | Use LaserEyes.cmd. Pick a camera from the top left. Demo.cmd intentionally disables other sources. |
| Camera missing or busy | Check Windows camera access for desktop apps. Close other camera users. Reconnect the device, click ↻ and select it again. |
| Video file does not play | Try a local MP4 encoded as H.264. A supported extension does not guarantee a supported codec. |
| Beams vanish or jump | Face the light and keep both eyes visible. The app follows one face. Try a fixed direction and increase intensity. |
| OBS error or black picture | Stop other virtual camera producers. Install or repair OBS Studio including its virtual camera component. Click Retry output, then reselect OBS Virtual Camera in the receiving app. |
| Choppy video | Choose 720p for large sources or Source size for a small camera. Start with Natural, then add one effect at a time. If capture is still slow, lower the source resolution in its own driver. |
| Old image after a format change | Toggle video in the receiving app. Some clients choose a format only when they open the camera. |

# Помощь

[Главная](README.ru.md)

| Что случилось | Что попробовать |
| --- | --- |
| Установщик не видит Python | Установи [Python 3.11 x64](https://www.python.org/downloads/release/python-3119/) с Python Launcher. Снова открой Setup.cmd. |
| В чёрном окне ошибка | Распакуй весь архив в папку, куда можно записывать файлы. Подключись к интернету и запусти Setup.cmd. После установки Check.cmd повторит проверку и оставит результат на экране. |
| На телефоне видео есть, на ПК чёрный экран | Обнови Laser Eyes на ПК до 2.1.1. Сканируй новый QR. [Проверка соединения](phone.md#если-нет-связи). |
| Виден только робот | Открой LaserEyes.cmd и выбери камеру слева вверху. В Demo.cmd доступен только робот. |
| Камера занята или пропала | Разреши доступ к камере для классических приложений в Windows. Закрой другие программы, использующие камеру. Переподключи устройство, нажми ↻ и выбери его снова. |
| Видео не открывается | Попробуй локальный MP4 с кодеком H.264. Поддержка зависит от кодека внутри файла. |
| Лучи пропадают | Встань лицом к свету. Оба глаза должны быть видны. Проверь силу эффекта и попробуй фиксированное направление. |
| Ошибка OBS или чёрный экран | Останови вывод из других приложений. Установи или восстанови OBS Studio с компонентом виртуальной камеры. Нажми «Повторить вывод» и заново выбери OBS Virtual Camera в приложении для звонков. |
| Видео тормозит | Для большого кадра попробуй 720p, для маленького оставь размер источника. Начни с естественных цветов и добавляй эффекты по одному. Если задержка осталась, снизь разрешение в настройках самой камеры. |
| После смены размера картинка застыла | Выключи и снова включи видео в приложении для звонков. Некоторые программы определяют размер кадра только при подключении. |
