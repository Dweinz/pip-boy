import time
import tkinter as tk
from tkinter import font
from queue import SimpleQueue

from gpiozero import LED

from pipboy_data import PipState, format_time
from pipboy_input import PipBoyInput

from ui.theme import Theme
from ui.effects import Scanlines, SweepLine, Flicker
from ui.screens.stat import StatScreen
from ui.screens.inv import InvScreen
from ui.screens.data import DataScreen
from ui.screens.map import MapScreen

class PipBoyApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Pip-Boy Mock (Modular)")

        self.theme = Theme()
        self.state = PipState()

        # Hardware
        self.led = LED(17)  # din LED
        self.actions = SimpleQueue()

        # 6 knappar (BCM):
        # LEFT=22, RIGHT=23, UP=24, DOWN=25, OK=27, BACK=18
        self.button_pins = {
            "LEFT": 22,
            "RIGHT": 23,
            "UP": 24,
            "DOWN": 25,
            "OK": 27,
            "BACK": 18,
        }
        self.input = PipBoyInput(self.actions, self.button_pins)

        # Screens
        self.screens = {
            "STAT": StatScreen(),
            "INV": InvScreen(),
            "DATA": DataScreen(),
            "MAP": MapScreen(),
        }
        self.tabs = ["STAT", "INV", "DATA", "MAP"]
        self.active_tab_idx = 0
        self.active_screen = self.screens[self.tabs[self.active_tab_idx]]

        # Effects (animation)
        self.scanlines = Scanlines()
        self.sweep = SweepLine(speed_px_per_s=260)
        self.flicker = Flicker()

        # Tk styling
        self.root.configure(bg=self.theme.BG)
        self.font_mono = font.Font(family="Courier", size=14, weight="bold")
        self.font_big = font.Font(family="Courier", size=22, weight="bold")
        self.font_small = font.Font(family="Courier", size=11, weight="bold")

        self.canvas = tk.Canvas(self.root, bg=self.theme.BG, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        # Keyboard support (nice for dev)
        self.root.bind("<F11>", self._toggle_fullscreen)
        self.root.bind("<Escape>", self._escape)
        self.root.bind("<Left>", lambda e: self.dispatch("LEFT"))
        self.root.bind("<Right>", lambda e: self.dispatch("RIGHT"))
        self.root.bind("<Up>", lambda e: self.dispatch("UP"))
        self.root.bind("<Down>", lambda e: self.dispatch("DOWN"))
        self.root.bind("<Return>", lambda e: self.dispatch("OK"))
        self.root.bind("<BackSpace>", lambda e: self.dispatch("BACK"))

        self.fullscreen = False
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self._last = time.time()
        self._loop()

    def run(self):
        self.root.minsize(900, 520)
        self.root.mainloop()

    def close(self):
        try:
            self.input.close()
            self.led.off()
            self.led.close()
        finally:
            self.root.destroy()

    def _toggle_fullscreen(self, _e=None):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def _escape(self, _e=None):
        if self.fullscreen:
            self.fullscreen = False
            self.root.attributes("-fullscreen", False)
        else:
            self.close()

    # ---- UI helpers (used by screens) ----
    def draw_title(self, c, x, y, text):
        c.create_text(x, y, anchor="nw", text=text, fill=self.theme.PIP_GREEN, font=self.font_big)

    def draw_panel(self, x1, y1, x2, y2):
        c = self.canvas
        c.create_rectangle(x1, y1, x2, y2, outline=self.theme.PIP_GREEN_DIM, width=2, fill=self.theme.BG_PANEL)

        # subtle grid
        step = 28
        for x in range(int(x1) + step, int(x2), step):
            c.create_line(x, y1, x, y2, fill=self.theme.GRID)
        for y in range(int(y1) + step, int(y2), step):
            c.create_line(x1, y, x2, y, fill=self.theme.GRID)

    def draw_bar(self, x1, y, x2, value_0_100, label):
        c = self.canvas
        c.create_text(x1, y - 18, anchor="nw", text=label, fill=self.theme.PIP_GREEN, font=self.font_mono)
        c.create_rectangle(x1, y, x2, y + 18, outline=self.theme.PIP_GREEN_DIM, width=2)
        fill_w = int((x2 - x1) * max(0, min(100, value_0_100)) / 100)
        if fill_w > 6:
            c.create_rectangle(x1 + 2, y + 2, x1 + fill_w - 2, y + 16, outline="", fill=self.theme.PIP_GREEN_DIM)

    # ---- Input dispatch ----
    def poll_actions(self):
        while not self.actions.empty():
            kind, name = self.actions.get()
            if kind == "press":
                self.dispatch(name)

    def set_tab(self, idx: int):
        idx %= len(self.tabs)
        if idx == self.active_tab_idx:
            return
        self.active_screen.on_exit(self)
        self.active_tab_idx = idx
        self.active_screen = self.screens[self.tabs[self.active_tab_idx]]
        self.active_screen.on_enter(self)

    def dispatch(self, action: str):
        # Global navigation first
        if action == "LEFT":
            self.set_tab(self.active_tab_idx - 1)
            return
        if action == "RIGHT":
            self.set_tab(self.active_tab_idx + 1)
            return
        if action == "BACK":
            self.set_tab(0)
            return

        # Screen-specific
        self.active_screen.handle_action(self, action)

    # ---- Main loop ----
    def _loop(self):
        now = time.time()
        dt = now - self._last
        self._last = now

        self.state.tick()
        self.poll_actions()

        # Tick effects + screen
        self.flicker.tick(dt)
        self.sweep.tick(dt, self.canvas.winfo_height())
        self.active_screen.tick(self, dt)

        # Render
        self.render()

        # 20 fps-ish: bra för små animationer
        self.root.after(50, self._loop)

    def render(self):
        c = self.canvas
        c.delete("all")
        w = c.winfo_width()
        h = c.winfo_height()

        # Background effects
        self.scanlines.render(c, w, h, intensity=self.flicker.value)
        self.sweep.render(c, w, color=self.theme.PIP_GREEN_DIM)

        # Outer frame
        pad = 18
        c.create_rectangle(pad, pad, w - pad, h - pad, outline=self.theme.PIP_GREEN_DIM, width=3)

        # Header
        header_h = 70
        c.create_rectangle(pad+6, pad+6, w-pad-6, pad+header_h,
                           outline=self.theme.PIP_GREEN_DIM, width=2, fill=self.theme.BG_PANEL)

        c.create_text(pad + 20, pad + 20, anchor="nw",
                      text=f"{format_time()}   {self.state.location}",
                      fill=self.theme.PIP_GREEN, font=self.font_mono)

        # Tabs
        tab_text = "  ".join([
            f"[{t}]" if i == self.active_tab_idx else f" {t} "
            for i, t in enumerate(self.tabs)
        ])
        c.create_text(w - pad - 20, pad + 42, anchor="ne",
                      text=tab_text, fill=self.theme.PIP_GREEN, font=self.font_mono)

        # Panels
        body_top = pad + header_h + 10
        body_pad = 12
        left_w = int(w * 0.62)

        lx1 = pad + 6
        ly1 = body_top
        lx2 = lx1 + left_w
        ly2 = h - pad - 6
        self.draw_panel(lx1, ly1, lx2, ly2)

        rx1 = lx2 + body_pad
        ry1 = body_top
        rx2 = w - pad - 6
        ry2 = ly2
        self.draw_panel(rx1, ry1, rx2, ry2)

        # Screen render
        rects = (lx1, ly1, lx2, ly2, rx1, ry1, rx2, ry2)
        self.active_screen.render(self, c, rects)

        # Footer
        c.create_text(pad + 20, h - pad - 30, anchor="nw",
                      text="GPIO: LEFT/RIGHT tab | UP/DOWN nav | OK action | BACK->STAT | F11 fullscreen | Esc",
                      fill=self.theme.PIP_GREEN_DIM, font=self.font_small)
