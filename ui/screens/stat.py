from ui.screen_base import ScreenBase

class StatScreen(ScreenBase):
    name = "STAT"

    def handle_action(self, app, action: str):
        if action == "UP":
            app.state.level += 1
        elif action == "DOWN":
            app.state.level = max(0, app.state.level - 1)
        elif action == "OK":
            app.led.toggle()

    def render(self, app, c, rects):
        lx1, ly1, lx2, ly2, rx1, ry1, rx2, ry2 = rects

        app.draw_title(c, lx1 + 18, ly1 + 14, "STATUS")

        bx1 = lx1 + 18
        bx2 = lx2 - 18
        y = ly1 + 70
        app.draw_bar(bx1, y, bx2, app.state.hp, f"HP   {app.state.hp:3d}/100")
        y += 60
        app.draw_bar(bx1, y, bx2, app.state.ap, f"AP   {app.state.ap:3d}/100")
        y += 60
        rads_for_bar = min(100, int(app.state.rads / 5))
        app.draw_bar(bx1, y, bx2, rads_for_bar, f"RADS {app.state.rads:3d}")

        app.draw_title(c, rx1 + 18, ry1 + 14, "INFO")
        info = [
            f"LEVEL:  {app.state.level}",
            f"CAPS:   {app.state.caps}",
            f"WEIGHT: {app.state.weight}/{app.state.weight_max}",
            "",
            "OK: toggla LED",
            "UP/DOWN: LEVEL",
            "BACK: STAT",
        ]
        yy = ry1 + 70
        for line in info:
            c.create_text(rx1 + 18, yy, anchor="nw", text=line,
                          fill=app.theme.PIP_GREEN, font=app.font_mono)
            yy += 26
