# pipboy_ui.py
import tkinter as tk
from tkinter import font
from signal import pause
from queue import SimpleQueue
from pipboy_data import PipState, format_time

from gpiozero import Button, LED

PIP_GREEN = "#35ff5b"
PIP_GREEN_DIM = "#1fbf3e"
BG = "#041006"          # mörkgrön/svart
BG_PANEL = "#061a09"
GRID = "#0c3a14"

TABS = ["STAT", "INV", "DATA", "MAP"]

class PipBoyApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Pip-Boy Mock")

        # Fullscreen toggle
        self.fullscreen = False
        self.root.bind("<F11>", self._toggle_fullscreen)
        self.root.bind("<Escape>", self._exit_or_unfullscreen)

        # Keyboard navigation (nice even with buttons)
        self.active_tab = 0
        self.root.bind("<Left>", lambda e: self._tab(-1))
        self.root.bind("<Right>", lambda e: self._tab(+1))
        self.root.bind("a", lambda e: self._tab(-1))
        self.root.bind("d", lambda e: self._tab(+1))
        self.root.bind("<Up>", lambda e: self._nav("UP"))
        self.root.bind("<Down>", lambda e: self._nav("DOWN"))
        self.root.bind("<Return>", lambda e: self._nav("OK"))
        self.root.bind("<BackSpace>", lambda e: self._nav("BACK"))

        # State
        self.state = PipState()

        # UI selection state per tab
        self.inv_index = 0
        self.data_index = 0
        self.map_index = 0

        # Example lists
        self.inv_items = [
            ("10mm Pistol", "DMG 18", "COND 74%"),
            ("Stimpak", "HEAL 30", "x 3"),
            ("RadAway", "RADS -", "x 1"),
            ("Scrap Metal", "", "x 7"),
            ("Fusion Cell", "", "x 24"),
            ("Bobby Pin", "", "x 11"),
        ]
        self.data_logs = [
            "[08:12] Boot sequence OK",
            "[08:13] Sensor feed connected",
            "[08:14] Radio link: stable",
            "[08:16] New marker: 'Fuse Box'",
            "[08:18] Warning: RADS rising",
            "[08:20] Cache: synced",
        ]
        self.map_markers = [
            ("OUTPOST", 0.25, 0.30),
            ("RUINS",   0.75, 0.38),
            ("RIVER",   0.40, 0.78),
            ("FUSE BOX",0.62, 0.58),
        ]

        # Styling
        self.root.configure(bg=BG)
        self.mono = font.Font(family="Courier", size=14, weight="bold")
        self.mono_big = font.Font(family="Courier", size=22, weight="bold")
        self.mono_small = font.Font(family="Courier", size=11, weight="bold")

        # Canvas
        self.canvas = tk.Canvas(self.root, bg=BG, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.root.bind("<Configure>", lambda e: self._redraw())

        # GPIO (buttons + LED)
        # LED already on GPIO17 (your setup)
        self.led = LED(17)

        # Action queue to safely communicate from gpiozero callbacks -> Tk thread
        self.actions = SimpleQueue()

        # Button mapping (BCM GPIO numbers)
        # LEFT/RIGHT for tabs; UP/DOWN for list selection; OK/BACK for actions
        self.btn_pins = {
            "LEFT": 22,   # physical pin 15
            "RIGHT": 23,  # physical pin 16
            "UP": 24,     # physical pin 18
            "DOWN": 25,   # physical pin 22
            "OK": 27,     # physical pin 13
            "BACK": 18,   # physical pin 12
        }

        self.buttons = {}
        for name, pin in self.btn_pins.items():
            b = Button(pin, pull_up=True, bounce_time=0.05)
            b.when_pressed = (lambda n=name: self.actions.put(("press", n)))
            self.buttons[name] = b

        # Clean shutdown
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # Periodic update
        self._loop()

    def run(self):
        self.root.minsize(800, 480)
        self.root.mainloop()

    def _on_close(self):
        # Cleanup GPIO
        try:
            for b in self.buttons.values():
                b.close()
            self.led.off()
            self.led.close()
        finally:
            self.root.destroy()

    def _toggle_fullscreen(self, _event=None):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def _exit_or_unfullscreen(self, _event=None):
        if self.fullscreen:
            self.fullscreen = False
            self.root.attributes("-fullscreen", False)
        else:
            self._on_close()

    def _tab(self, direction: int):
        self.active_tab = (self.active_tab + direction) % len(TABS)
        self._redraw()

    def _nav(self, action_name: str):
        """Handle logical navigation actions (from keyboard or GPIO)."""
        tab = TABS[self.active_tab]

        if action_name == "LEFT":
            self._tab(-1)
            return
        if action_name == "RIGHT":
            self._tab(+1)
            return
        if action_name == "BACK":
            self.active_tab = 0
            self._redraw()
            return

        if tab == "STAT":
            # STAT: UP/DOWN tweaks values; OK toggles LED
            if action_name == "UP":
                self.state.level += 1
            elif action_name == "DOWN":
                self.state.level = max(0, self.state.level - 1)
            elif action_name == "OK":
                self.led.toggle()

        elif tab == "INV":
            if action_name == "UP":
                self.inv_index = max(0, self.inv_index - 1)
            elif action_name == "DOWN":
                self.inv_index = min(len(self.inv_items) - 1, self.inv_index + 1)
            elif action_name == "OK":
                # Example: "use" item -> blink LED once
                self._blink_led()

        elif tab == "DATA":
            if action_name == "UP":
                self.data_index = max(0, self.data_index - 1)
            elif action_name == "DOWN":
                self.data_index = min(len(self.data_logs) - 1, self.data_index + 1)
            elif action_name == "OK":
                # Example: acknowledge log -> reduce rads slightly
                self.state.rads = max(0, self.state.rads - 1)

        elif tab == "MAP":
            if action_name in ("UP", "DOWN"):
                # cycle markers
                step = -1 if action_name == "UP" else 1
                self.map_index = (self.map_index + step) % len(self.map_markers)
            elif action_name == "OK":
                # Example: zoom/center marker -> blink LED twice
                self._blink_led(times=2)

        self._redraw()

    def _blink_led(self, times: int = 1):
        # Non-blocking blink via Tk after()
        def one_blink(i):
            if i >= times:
                self.led.off()
                return
            self.led.on()
            self.root.after(90, lambda: self.led.off())
            self.root.after(180, lambda: one_blink(i + 1))
        one_blink(0)

    def _poll_actions(self):
        while not self.actions.empty():
            kind, name = self.actions.get()
            if kind == "press":
                self._nav(name)

    def _loop(self):
        self.state.tick()
        self._poll_actions()
        self._redraw()
        self.root.after(100, self._loop)  # ~10 fps

    def _redraw(self):
        c = self.canvas
        c.delete("all")
        w = c.winfo_width()
        h = c.winfo_height()

        # CRT-ish scanlines
        self._draw_scanlines(w, h)

        # Outer frame
        pad = 18
        c.create_rectangle(pad, pad, w - pad, h - pad, outline=PIP_GREEN_DIM, width=3)

        # Header
        header_h = 70
        c.create_rectangle(pad+6, pad+6, w-pad-6, pad+header_h, outline=PIP_GREEN_DIM, width=2, fill=BG_PANEL)
        c.create_text(pad + 20, pad + 20, anchor="nw",
                      text=f"{format_time()}   {self.state.location}",
                      fill=PIP_GREEN, font=self.mono)

        # Tabs
        tab_y = pad + 42
        tab_x = w - pad - 20
        tab_text = "  ".join([f"[{t}]" if i == self.active_tab else f" {t} "
                              for i, t in enumerate(TABS)])
        c.create_text(tab_x, tab_y, anchor="ne", text=tab_text, fill=PIP_GREEN, font=self.mono)

        # Body panels
        body_top = pad + header_h + 10
        body_pad = 12

        left_w = int(w * 0.62)
        # Left panel
        lx1 = pad + 6
        ly1 = body_top
        lx2 = lx1 + left_w
        ly2 = h - pad - 6
        self._panel(lx1, ly1, lx2, ly2)

        # Right panel
        rx1 = lx2 + body_pad
        ry1 = body_top
        rx2 = w - pad - 6
        ry2 = ly2
        self._panel(rx1, ry1, rx2, ry2)

        # Render current tab content
        tab = TABS[self.active_tab]
        if tab == "STAT":
            self._stat_screen(lx1, ly1, lx2, ly2, rx1, ry1, rx2, ry2)
        elif tab == "INV":
            self._inv_screen(lx1, ly1, lx2, ly2, rx1, ry1, rx2, ry2)
        elif tab == "DATA":
            self._data_screen(lx1, ly1, lx2, ly2, rx1, ry1, rx2, ry2)
        elif tab == "MAP":
            self._map_screen(lx1, ly1, lx2, ly2, rx1, ry1, rx2, ry2)

        # Footer hint (buttons)
        c.create_text(pad + 20, h - pad - 30, anchor="nw",
                      text="GPIO: LEFT/RIGHT tab | UP/DOWN navigera | OK action | BACK -> STAT | F11 fullscreen | Esc",
                      fill=PIP_GREEN_DIM, font=self.mono_small)

    def _panel(self, x1, y1, x2, y2):
        self.canvas.create_rectangle(x1, y1, x2, y2, outline=PIP_GREEN_DIM, width=2, fill=BG_PANEL)
        # Subtle grid
        step = 28
        for x in range(int(x1) + step, int(x2), step):
            self.canvas.create_line(x, y1, x, y2, fill=GRID)
        for y in range(int(y1) + step, int(y2), step):
            self.canvas.create_line(x1, y, x2, y, fill=GRID)

    def _bar(self, x1, y, x2, value, label):
        # value 0..100
        c = self.canvas
        c.create_text(x1, y - 18, anchor="nw", text=label, fill=PIP_GREEN, font=self.mono)
        c.create_rectangle(x1, y, x2, y + 18, outline=PIP_GREEN_DIM, width=2)
        fill_w = int((x2 - x1) * max(0, min(100, value)) / 100)
        if fill_w > 6:
            c.create_rectangle(x1 + 2, y + 2, x1 + fill_w - 2, y + 16, outline="", fill=PIP_GREEN_DIM)

    def _stat_screen(self, lx1, ly1, lx2, ly2, rx1, ry1, rx2, ry2):
        c = self.canvas
        c.create_text(lx1 + 18, ly1 + 14, anchor="nw", text="STATUS", fill=PIP_GREEN, font=self.mono_big)

        # Bars
        bx1 = lx1 + 18
        bx2 = lx2 - 18
        y = ly1 + 70
        self._bar(bx1, y, bx2, self.state.hp, f"HP   {self.state.hp:3d}/100")
        y += 60
        self._bar(bx1, y, bx2, self.state.ap, f"AP   {self.state.ap:3d}/100")
        y += 60
        rads_for_bar = min(100, int(self.state.rads / 5))
        self._bar(bx1, y, bx2, rads_for_bar, f"RADS {self.state.rads:3d}")

        c.create_text(rx1 + 18, ry1 + 14, anchor="nw", text="INFO", fill=PIP_GREEN, font=self.mono_big)
        info = [
            f"LEVEL:  {self.state.level}",
            f"CAPS:   {self.state.caps}",
            f"WEIGHT: {self.state.weight}/{self.state.weight_max}",
            "",
            "OK togglar LED",
            "UP/DOWN ändrar LEVEL",
            "BACK -> STAT",
        ]
        yy = ry1 + 70
        for line in info:
            c.create_text(rx1 + 18, yy, anchor="nw", text=line, fill=PIP_GREEN, font=self.mono)
            yy += 26

    def _inv_screen(self, lx1, ly1, lx2, ly2, rx1, ry1, rx2, ry2):
        c = self.canvas
        c.create_text(lx1 + 18, ly1 + 14, anchor="nw", text="INVENTORY", fill=PIP_GREEN, font=self.mono_big)

        yy = ly1 + 70
        for i, (name, a, b) in enumerate(self.inv_items):
            prefix = ">" if i == self.inv_index else " "
            color = PIP_GREEN if i == self.inv_index else PIP_GREEN_DIM
            c.create_text(lx1 + 18, yy, anchor="nw", text=f"{prefix} {name}", fill=color, font=self.mono)
            right = f"{a}   {b}".strip()
            c.create_text(lx2 - 18, yy, anchor="ne", text=right, fill=color, font=self.mono)
            yy += 32

        c.create_text(rx1 + 18, ry1 + 14, anchor="nw", text="DETAILS", fill=PIP_GREEN, font=self.mono_big)
        name, a, b = self.inv_items[self.inv_index]
        c.create_text(rx1 + 18, ry1 + 70, anchor="nw",
                      text=f"{name}\n{a}\n{b}\n\nOK: blink LED\nUP/DOWN: välj item",
                      fill=PIP_GREEN, font=self.mono)

    def _data_screen(self, lx1, ly1, lx2, ly2, rx1, ry1, rx2, ry2):
        c = self.canvas
        c.create_text(lx1 + 18, ly1 + 14, anchor="nw", text="DATA", fill=PIP_GREEN, font=self.mono_big)

        yy = ly1 + 70
        for i, line in enumerate(self.data_logs):
            prefix = ">" if i == self.data_index else " "
            color = PIP_GREEN if i == self.data_index else PIP_GREEN_DIM
            c.create_text(lx1 + 18, yy, anchor="nw", text=f"{prefix} {line}", fill=color, font=self.mono)
            yy += 28

        c.create_text(rx1 + 18, ry1 + 14, anchor="nw", text="ACTIONS", fill=PIP_GREEN, font=self.mono_big)
        c.create_text(rx1 + 18, ry1 + 70, anchor="nw",
                      text="OK: RADS -1\nUP/DOWN: välj logg\nBACK: STAT",
                      fill=PIP_GREEN, font=self.mono)

    def _map_screen(self, lx1, ly1, lx2, ly2, rx1, ry1, rx2, ry2):
        c = self.canvas
        c.create_text(lx1 + 18, ly1 + 14, anchor="nw", text="MAP", fill=PIP_GREEN, font=self.mono_big)

        # map area bounds inside left panel
        mx1, my1 = lx1 + 18, ly1 + 70
        mx2, my2 = lx2 - 18, ly2 - 18
        c.create_rectangle(mx1, my1, mx2, my2, outline=PIP_GREEN_DIM, width=2)

        # markers
        for i, (name, fx, fy) in enumerate(self.map_markers):
            x = int(mx1 + fx * (mx2 - mx1))
            y = int(my1 + fy * (my2 - my1))
            selected = (i == self.map_index)
            c.create_rectangle(x - 4, y - 4, x + 4, y + 4, outline=PIP_GREEN if selected else PIP_GREEN_DIM, width=2)
            if selected:
                c.create_text(x + 10, y - 12, anchor="nw", text=name, fill=PIP_GREEN, font=self.mono)
            else:
                c.create_text(x + 10, y - 12, anchor="nw", text=name, fill=PIP_GREEN_DIM, font=self.mono_small)

        c.create_text(rx1 + 18, ry1 + 14, anchor="nw", text="NAV", fill=PIP_GREEN, font=self.mono_big)
        name, fx, fy = self.map_markers[self.map_index]
        c.create_text(rx1 + 18, ry1 + 70, anchor="nw",
                      text=f"Selected:\n- {name}\n\nUP/DOWN: välj\nOK: blink x2",
                      fill=PIP_GREEN, font=self.mono)

    def _draw_scanlines(self, w, h):
        for y in range(0, h, 4):
            self.canvas.create_line(0, y, w, y, fill="#031006")


