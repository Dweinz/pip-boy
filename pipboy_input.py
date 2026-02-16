from queue import SimpleQueue
from gpiozero import Button

class PipBoyInput:
    """
    En knapp per GPIO, koppling: GPIO -> knapp -> GND, med pull_up=True.
    Tryck = LOW => when_pressed triggas.
    """
    def __init__(self, action_queue: SimpleQueue, pins: dict[str, int]):
        self.q = action_queue
        self.buttons: dict[str, Button] = {}

        for name, bcm_pin in pins.items():
            b = Button(bcm_pin, pull_up=True, bounce_time=0.05)
            b.when_pressed = (lambda n=name: self.q.put(("press", n)))
            self.buttons[name] = b

    def close(self):
        for b in self.buttons.values():
            b.close()
