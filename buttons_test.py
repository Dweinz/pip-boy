from gpiozero import Button
from signal import pause

pins = {
    "LEFT": 22,
    "RIGHT": 23,
    "UP": 24,
    "DOWN": 25,
    "OK": 27,
    "BACK": 18,
}

buttons = {}
for name, pin in pins.items():
    b = Button(pin, pull_up=True, bounce_time=0.05)  # 50ms debounce
    b.when_pressed = lambda n=name: print(f"{n} pressed")
    b.when_released = lambda n=name: print(f"{n} released")
    buttons[name] = b

print("Tryck på knapparna. Ctrl+C avslutar.")
pause()
