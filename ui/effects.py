import random

def _scale_hex(hex_color: str, factor: float) -> str:
    hex_color = hex_color.lstrip("#")
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)
    r = max(0, min(255, int(r * factor)))
    g = max(0, min(255, int(g * factor)))
    b = max(0, min(255, int(b * factor)))
    return f"#{r:02x}{g:02x}{b:02x}"

class Flicker:
    """Subtil intensitetsvariation 0.85..1.0"""
    def __init__(self):
        self.value = 0.92

    def tick(self, _dt: float):
        self.value = 0.85 + random.random() * 0.15

class Scanlines:
    def render(self, canvas, w: int, h: int, intensity: float = 1.0):
        # mörka scanlines; intensity påverkar hur starka de är
        base = "#031006"
        col = _scale_hex(base, 0.85 + (intensity * 0.15))
        for y in range(0, h, 4):
            canvas.create_line(0, y, w, y, fill=col)

class SweepLine:
    def __init__(self, speed_px_per_s: float = 240.0):
        self.y = 0.0
        self.speed = speed_px_per_s

    def tick(self, dt: float, h: int):
        if h <= 0:
            return
        self.y = (self.y + self.speed * dt) % h

    def render(self, canvas, w: int, color: str):
        y = int(self.y)
        canvas.create_line(0, y, w, y, fill=color, width=2)
