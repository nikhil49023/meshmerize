"""Calibrated six-channel camera proxy; positive error means tape on the LEFT.

Only a fresh observation is returned. The portable controller confirms a finish
using travelled distance; counting repeated images never confirms a finish.
"""
from dataclasses import dataclass
import cv2
import numpy as np

LINE, LEFT, RIGHT, STRAIGHT, WIDE = 1, 2, 4, 8, 16


@dataclass(frozen=True)
class SensorSample:
    readings: tuple[float, ...]
    error: float
    flags: int


class QTREmulator:
    def __init__(self, num_sensors=6, span_px=132, y_sample_ratio=0.50,
                 black_level=15.0, white_level=190.0):
        if num_sensors < 3 or span_px <= 0 or not 0 <= y_sample_ratio < 1:
            raise ValueError("Invalid sensor sampling geometry")
        if not 0 <= black_level < white_level <= 255:
            raise ValueError("Distinct black/white calibration levels are required")
        self.num_sensors, self.span_px, self.y_sample_ratio = num_sensors, span_px, y_sample_ratio
        self.black_level, self.white_level = black_level, white_level
        self.last_position = (num_sensors - 1) * 500.0

    def observe(self, image):
        if (not isinstance(image, np.ndarray) or image.dtype != np.uint8 or image.ndim != 3 or
                image.shape[2] != 3 or min(image.shape[:2]) < 8):
            raise ValueError("Expected a nonempty uint8 BGR image")
        h, w, _ = image.shape
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float32)
        norm = np.clip((gray - self.black_level) / (self.white_level - self.black_level), 0, 1)
        row, center = int(h * self.y_sample_ratio), (w - 1) / 2
        span = min(self.span_px, w - 3)
        xs = np.linspace(center - span / 2, center + span / 2, self.num_sensors)
        readings = tuple(float(norm[max(0, row - 1):min(h, row + 2),
                                    max(0, int(x) - 1):min(w, int(x) + 2)].mean()) for x in xs)
        total, flags = sum(readings), 0
        error = 0.0
        contrast = max(readings) - min(readings)
        if total > 0.4 and (contrast > 0.25 or min(readings) > 0.65):
            flags |= LINE
            error = sum((1 - 2 * i / (self.num_sensors - 1)) * v for i, v in enumerate(readings)) / total
        middle = self.num_sensors // 2
        center_active = bool(flags & LINE) and max(readings[max(0, middle - 1):middle + 1]) > 0.60
        if center_active:
            flags |= STRAIGHT
        both_center = flags & LINE and min(readings[max(0, middle - 1):middle + 1]) > 0.60
        if readings[0] > 0.60 and both_center:
            flags |= LEFT
        if readings[-1] > 0.60 and both_center:
            flags |= RIGHT
        roi = norm[h // 8:h * 7 // 8, w // 8:w * 7 // 8]
        if float((roi > 0.65).mean()) > 0.90 and all(v > 0.65 for v in readings):
            flags |= WIDE
        return SensorSample(readings, float(np.clip(error, -1, 1)), flags)

    def process_image(self, image):
        """Compatibility tuple for diagnostics; control calls observe()."""
        sample = self.observe(image)
        total = sum(sample.readings)
        if total > 0.4:
            self.last_position = sum(i * 1000 * v for i, v in enumerate(sample.readings)) / total
        landmark = "LINE" if sample.flags & LINE else "OFF_LINE"
        if sample.flags & LEFT and sample.flags & RIGHT:
            landmark = "CROSS_OR_T"
        elif sample.flags & LEFT:
            landmark = "BRANCH_LEFT"
        elif sample.flags & RIGHT:
            landmark = "BRANCH_RIGHT"
        if sample.flags & WIDE:
            landmark = "FINISH_CANDIDATE"
        return list(sample.readings), self.last_position, sample.error, landmark
