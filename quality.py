import cv2 as cv
import numpy as np

# Soft contrast curve with protected shadows and highlights.
x = np.arange(256, dtype=np.float32) / 255
curve = np.clip(255 * (x + 0.052 * np.sin((x - 0.5) * np.pi * 2)), 0, 255).astype(
    "uint8"
)
matrix = np.array(
    [[1.088, -0.059, -0.029], [-0.011, 1.041, -0.030], [-0.011, -0.059, 1.070]],
    np.float32,
)


def grade(frame):
    # Limit sharpening to strong edges and avoid amplifying compression noise.
    gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
    soft = cv.GaussianBlur(gray, (5, 5), 1.05)
    detail = cv.subtract(gray, soft, dtype=cv.CV_16S)
    detail = np.sign(detail) * np.clip(np.abs(detail) - 3, 0, 15)
    tone = cv.addWeighted(cv.LUT(gray, curve), 1, detail, 0.8, 0, dtype=cv.CV_8U)
    delta = cv.subtract(tone, gray, dtype=cv.CV_16S)
    result = cv.transform(frame, matrix)
    return cv.add(result, cv.merge([delta] * 3), dtype=cv.CV_8U)


def scale(frame, height):
    h, w = frame.shape[:2]
    if h >= height:
        return frame
    return cv.resize(
        frame, (round(w * height / h / 2) * 2, height), interpolation=cv.INTER_CUBIC
    )


"""Output geometry. Fit inside a landscape or portrait box without cropping."""


def output_size(width, height, target):
    if not target:
        return width, height
    ratio = min(target / min(width, height), (target * 16 / 9) / max(width, height))
    return tuple(max(2, round(value * ratio / 2) * 2) for value in (width, height))


def resize(frame, target):
    h, w = frame.shape[:2]
    size = output_size(w, h, target)
    if size == (w, h):
        return frame
    return cv.resize(
        frame, size, interpolation=cv.INTER_AREA if size[1] < h else cv.INTER_CUBIC
    )


def colorize(frame, look):
    if look == 1:
        return grade(frame)
    if look == 2:
        return cv.cvtColor(cv.cvtColor(frame, cv.COLOR_BGR2GRAY), cv.COLOR_GRAY2BGR)
    if look == 3:
        return cv.transform(
            frame,
            np.array(
                [[1.1, 0.04, 0, 4], [0, 0.99, 0, 0], [0.01, 0, 1.05, 3]], np.float32
            ),
        )
    return frame
