from ui.screen_base import ScreenBase

class MapScreen(ScreenBase):
    name = "MAP"

    def on_enter(self, app):
        if not hasattr(app, "map_index"):
            app.map_index = 0
        if not hasattr(app, "map_markers"):
            app.map_markers = [
                ("OUTPOST", 0.25, 0.30),
                ("RUINS",   0.75, 0.38),
                ("RIVER",   0.40, 0.78),
                ("FUSE BOX",0.62, 0.58),
            ]

        # little pulse animation on selected marker
        self._pulse = 0.0
        self._pulse_dir = 1.0

    def tick(self, app, dt: float):
        self._pulse += self._pulse_dir * dt * 2.5
        if self._pulse > 1.0:
            self._pulse = 1.0
            self._pulse_dir = -1.0
        elif self._pulse < 0.0:
            self._pulse = 0.0
            self._pulse_dir = 1.0

    def handle_action(self, app, action: str):
        if action == "UP":
            app.map_index = (app.map_index - 1) % len(app.map_markers)
        elif action == "DOWN":
            app.map_index = (app.map_index + 1) % len(app.map_markers)
        elif action == "OK":
            self._blink(app, times=2)

    def _blink(self, app, times=2):
        def one(i):
            if i >= times:
                app.led.off()
                return
            app.led.on()
            app.root.after(90, lambda: app.led.off())
            app.root.after(180, lambda: one(i + 1))
        one(0)

    def render(self, app, c, rects):
        lx1, ly1, lx2, ly2, rx1, ry1, rx2, ry2 = rects
        app.draw_title(c, lx1 + 18, ly1 + 14, "MAP")

        mx1, my1 = lx1 + 18, ly1 + 70
        mx2, my2 = lx2 - 18, ly2 - 18
        c.create_rectangle(mx1, my1, mx2, my2, outline=app.theme.PIP_GREEN_DIM, width=2)

        for i, (name, fx, fy) in enumerate(app.map_markers):
            x = int(mx1 + fx * (mx2 - mx1))
            y = int(my1 + fy * (my2 - my1))
            selected = (i == app.map_index)

            if selected:
                # pulsing size
                size = 4 + int(self._pulse * 6)
                col = app.theme.PIP_GREEN
                width = 2
            else:
                size = 4
                col = app.theme.PIP_GREEN_DIM
                width = 2

            c.create_rectangle(x - size, y - size, x + size, y + size, outline=col, width=width)
            c.create_text(x + 10, y - 12, anchor="nw",
                          text=name,
                          fill=app.theme.PIP_GREEN if selected else app.theme.PIP_GREEN_DIM,
                          font=app.font_mono if selected else app.font_small)

        app.draw_title(c, rx1 + 18, ry1 + 14, "NAV")
        name, fx, fy = app.map_markers[app.map_index]
        c.create_text(rx1 + 18, ry1 + 70, anchor="nw",
                      text=f"Selected:\n- {name}\n\nUP/DOWN: välj\nOK: blink x2\nBACK: STAT",
                      fill=app.theme.PIP_GREEN, font=app.font_mono)
