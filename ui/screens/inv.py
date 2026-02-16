from ui.screen_base import ScreenBase

class InvScreen(ScreenBase):
    name = "INV"

    def on_enter(self, app):
        if not hasattr(app, "inv_index"):
            app.inv_index = 0
        if not hasattr(app, "inv_items"):
            app.inv_items = [
                ("10mm Pistol", "DMG 18", "COND 74%"),
                ("Stimpak", "HEAL 30", "x 3"),
                ("RadAway", "RADS -", "x 1"),
                ("Scrap Metal", "", "x 7"),
                ("Fusion Cell", "", "x 24"),
                ("Bobby Pin", "", "x 11"),
            ]

    def handle_action(self, app, action: str):
        if action == "UP":
            app.inv_index = max(0, app.inv_index - 1)
        elif action == "DOWN":
            app.inv_index = min(len(app.inv_items) - 1, app.inv_index + 1)
        elif action == "OK":
            # liten feedback: blink LED 1 gång
            self._blink(app, times=1)

    def _blink(self, app, times=1):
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
        app.draw_title(c, lx1 + 18, ly1 + 14, "INVENTORY")

        yy = ly1 + 70
        for i, (name, a, b) in enumerate(app.inv_items):
            selected = (i == app.inv_index)
            prefix = ">" if selected else " "
            color = app.theme.PIP_GREEN if selected else app.theme.PIP_GREEN_DIM
            c.create_text(lx1 + 18, yy, anchor="nw", text=f"{prefix} {name}",
                          fill=color, font=app.font_mono)
            right = f"{a}   {b}".strip()
            c.create_text(lx2 - 18, yy, anchor="ne", text=right,
                          fill=color, font=app.font_mono)
            yy += 32

        app.draw_title(c, rx1 + 18, ry1 + 14, "DETAILS")
        name, a, b = app.inv_items[app.inv_index]
        c.create_text(rx1 + 18, ry1 + 70, anchor="nw",
                      text=f"{name}\n{a}\n{b}\n\nUP/DOWN: välj\nOK: blink",
                      fill=app.theme.PIP_GREEN, font=app.font_mono)
