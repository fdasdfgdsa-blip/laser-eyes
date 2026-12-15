"""Effect timing in monotonic seconds, independent of display refresh."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Mix:
    starts: tuple = (None,) * 4
    scene: float | None = None
    prism: float | None = None

    def at(self, now):
        s = self.scene
        if s is not None:
            t = now - s
            if t >= 17:
                return Mix()
            return Mix(
                (
                    s,
                    s + 3 if 3 <= t < 7 else s + 14 if t >= 14 else None,
                    s + 7 if 7 <= t < 9.5 else None,
                    s + 8 if 8 <= t < 11 else None,
                ),
                s,
                s + 11 if 11 <= t < 14 else None,
            )
        a, b, c, d = self.starts
        return Mix(
            (
                a,
                b,
                c if c is not None and now - c < 2.5 else None,
                d if d is not None and now - d < 3 else None,
            ),
            None,
            self.prism,
        )

    def toggle(self, key, now):
        current = self.at(now)
        if key == 0:
            return Mix()
        if key == 5:
            return Mix() if current.scene is not None else Mix(scene=now).at(now)
        if key == 6:
            return Mix(current.starts, None, now if current.prism is None else None)
        starts = list(current.starts)
        starts[key - 1] = now if starts[key - 1] is None or key == 3 else None
        return Mix(tuple(starts), None, current.prism)
