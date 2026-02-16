from dataclasses import dataclass
import time
import random

@dataclass
class PipState:
    hp: int = 85
    ap: int = 60
    rads: int = 12
    level: int = 5
    caps: int = 123
    weight: int = 34
    weight_max: int = 120
    location: str = "SANDBOX OUTPOST"
    quest: str = "Find the lost fuse"
    last_tick: float = time.time()

    def tick(self):
        now = time.time()
        dt = now - self.last_tick
        if dt < 0.2:
            return
        self.last_tick = now

        self.ap = max(0, min(100, self.ap + random.choice([-1, 0, 1])))
        self.rads = max(0, min(999, self.rads + random.choice([0, 0, 0, 1])))
        if random.random() < 0.05:
            self.hp = max(0, self.hp - 1)

def format_time():
    return time.strftime("%H:%M:%S")
