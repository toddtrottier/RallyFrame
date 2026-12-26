import time
import neopixel
from dfplayer import DFPlayer

NUM_LEDS = 60
RED = (255, 0, 0)
OFF = (0, 0, 0)
SNAKE_LEN = 8
SNAKE_DELAY_MS = 40
GOAL_MS = 15000

_np = None
_df = None


def _strip(pin):
    global _np
    if _np is None:
        _np = neopixel.NeoPixel(pin, NUM_LEDS)
    return _np


def _player():
    global _df
    if _df is None:
        _df = DFPlayer(uart_id=0, tx_pin_id=17, rx_pin_id=10)
        time.sleep(0.2)
        _df.volume(25)
        time.sleep(0.2)
    return _df


def turn_on_lights(pin):
    np = _strip(pin)
    np.fill(RED)
    np.write()


def turn_off_lights(pin):
    np = _strip(pin)
    np.fill(OFF)
    np.write()


def activate_goal_mode(led_pin):
    """Play the horn and run a snake on the strip until GOAL_MS elapses."""
    df = _player()
    df.play(1, 1)

    np = _strip(led_pin)
    start = time.ticks_ms()
    pos = 0
    while time.ticks_diff(time.ticks_ms(), start) < GOAL_MS:
        for i in range(NUM_LEDS):
            np[i] = OFF
        for i in range(SNAKE_LEN):
            np[(pos + i) % NUM_LEDS] = RED
        np.write()
        pos = (pos + 1) % NUM_LEDS
        time.sleep_ms(SNAKE_DELAY_MS)
