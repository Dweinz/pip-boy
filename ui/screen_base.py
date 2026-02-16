class ScreenBase:
    name = "BASE"

    def on_enter(self, app):  # optional
        pass

    def on_exit(self, app):   # optional
        pass

    def handle_action(self, app, action: str):
        pass

    def tick(self, app, dt: float):
        pass

    def render(self, app, canvas, rects):
        pass
