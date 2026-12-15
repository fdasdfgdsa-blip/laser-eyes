# Разработка

Целевая среда — Windows x64, CPython 3.11 с Tk. Запускай команды из корня проекта в PowerShell.

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe app.py --demo
~~~

Для реальной камеры убери флаг --demo. Тесты используют синтетические данные и подменяют виртуальную камеру. Для ручной проверки открой демо, нажми 5, дождись сброса эффектов, переключи качество и проверь вход OBS Virtual Camera в предварительном просмотре Discord.

## Как проходит кадр

1. app.py получает BGR-кадр через DirectShow либо из demo.py. В обычном режиме YuNet оценивает пять точек лица на уменьшенной копии. Координаты возвращаются в систему исходного кадра.
2. quality.py применяет цветовую матрицу и повышает локальный контраст в режимах Edit.
3. effects.py выбирает кадр для замедления и рисует грозу, лучи и огонь. Для буфера отведено до 125 кадров с бюджетом около 128 МиБ. На высоком разрешении глубина замедления уменьшается.
4. quality.scale увеличивает готовый кадр. app.py отправляет его в pyvirtualcam при включённом выводе. Поток Tk забирает последний кадр для предпросмотра, пропуская устаревшие.
5. Расписание сценки определено в App.update_modes. Для нового эффекта проверь также App.switch, App.__init__, Effects.render, горячие клавиши и тесты.

## Сторонние материалы

В комплект входит [YuNet из OpenCV Zoo](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet), файл face_detection_yunet_2023mar.onnx под именем face.onnx. Автор модели — Shiqi Yu. Условия MIT приведены в [LICENSE-YuNet.txt](../LICENSE-YuNet.txt). Контрольную сумму проверяет tests/test_app.py. Эта лицензия относится к модели. Python-пакеты устанавливаются отдельно по requirements.txt, OBS и iVCam в архив не входят.
