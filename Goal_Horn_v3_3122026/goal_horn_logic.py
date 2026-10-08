import urequests
import neopixel
import machine
import time


led_active = False
_np = None
_led_state = False  # tracks whether LEDs are currently ON or OFF
NUM_LEDS = 60

def get_team_score(URL, team):
    response = urequests.get(URL)
    data = response.json()
    response.close()

    games = data["games"]

    if not games:
        print(f"No game from {team} today.")
        return None

    latest_game = data["games"][0]

    if latest_game["awayTeam"]["abbrev"] == team:
        return latest_game["awayTeam"]["score"]
    else:
        return latest_game["homeTeam"]["score"]

def _led_timer_callback(t):
    global _led_state, led_active, _np
    if not led_active or _np is None:
        return

    RED = (255, 0, 0)
    OFF = (0, 0, 0)

    _led_state = not _led_state
    color = RED if _led_state else OFF

    for i in range(NUM_LEDS):
        _np[i] = color
    _np.write()

def goal_light_show_start(goal_led, flash_interval_ms=1000):
    """Start the flashing LED timer."""
    global led_active, _np, _led_state, _led_timer
    _np = neopixel.NeoPixel(goal_led, NUM_LEDS)
    _led_state = False
    led_active = True
    _led_timer = machine.Timer(0)
    _led_timer.init(
        period=flash_interval_ms,
        mode=machine.Timer.PERIODIC,
        callback=_led_timer_callback
    )

def goal_light_show_stop():
    """Stop the flashing LED timer and clear the strip."""
    global led_active, _np, _led_timer
    led_active = False
    if _led_timer:
        _led_timer.deinit()
    if _np:
        for i in range(NUM_LEDS):
            _np[i] = (0, 0, 0)
        _np.write()

def turn_on_goal_horn(play_audio, goal_led, wav_path="/sd/det_goal.wav"):
    """
    Play audio and flash LEDs simultaneously using a hardware timer.
    """
    print("GOAL!!! 🚨")
    goal_light_show_start(goal_led)
    try:
        play_audio(wav_path)
    except Exception as e:
        print("Audio playback failed:", e)
    finally:
        goal_light_show_stop()



