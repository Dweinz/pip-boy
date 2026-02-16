from ui.screen_base import ScreenBase

class DataScreen(ScreenBase):
    name = "DATA"

    def on_enter(self, app):
        if not hasattr(app, "data_index"):
            app.data_index = 0
        if not hasattr(app, "data_logs"):
            app.data_logs = [
                "[08:12] Boot sequence OK",
                "[08:13] Sensor feed connected",
                "[08:14] Radio link: stable",
                "[08:16] New marker: 'Fuse Box'",
                "[08:18] Warning: RADS rising",
                "[08:20] Cache: synced",
            ]

        # Typewriter animation state
        self._shown_chars = [min(len(s), 6) for s in app.data_logs]

    def tick(self, app, dt: float):
        # typewriter: bara på den valda raden
        i = app.data_index
        s = app.data_logs[i]
        self._shown_chars[i] = min(len(s), self._shown_chars[i] + int(40 * dt))

    def handle_action(self, app, action: str):
        if action == "UP":
            app.data_index = max(0, app.data_index - 1)
        elif action == "DOWN":
            app.data_index = min(len(app.data_logs) - 1, app.data_index + 1)
        elif action == "OK":
            app.state.rads = max(0, app.state.rads - 1)

    def render(self, app, c, rects):
        lx1, ly1, lx2, ly2, rx1, ry1, rx2, ry2 = rects
        app.draw_title(c, lx1 + 18, ly1 + 14, "DATA")

        yy = ly1 + 70
        for i, line in enumerate(app.data_logs):
            selected = (i == app.data_index)
            prefix = ">" if selected else " "
            color = app.theme.PIP_GREEN if selected else app.theme.PIP_GREEN_DIM

            # typewriter for selected line, full for others
            if selected:
                shown = line[: self._shown_chars[i]]
            else:
                shown = line

            c.create_text(lx1 + 18, yy, anchor="nw",
                          text=f"{prefix} {shown}",
                          fill=color, font=app.font_mono)
            yy += 28

        app.draw_title(c, rx1 + 18, ry1 + 14, "ACTIONS")
        c.create_text(rx1 + 18, ry1 + 70, anchor="nw",
                      text="UP/DOWN: välj logg\nOK: RADS -1\nBACK: STAT",
                      fill=app.theme.PIP_GREEN, font=app.font_mono)
