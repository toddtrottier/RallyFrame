import time
import webserver
import network
import urequests
from machine import Pin
from config import load_wifi
from wifi import connect
from sound_light_logic import turn_on_lights, activate_goal_mode


DEVICE_NAME = "Todds-Goal-Horn-Setup"
TEAM = "DET"
URL = f"https://api-web.nhle.com/v1/club-schedule/{TEAM}/week/now"
POLL_MS = 15000
DEBOUNCE_MS = 250
BUTTON_PIN = 7
LED_PIN = 8

mode = "always on"
pending_toggle = False
_last_irq_ms = 0

led_pin = Pin(LED_PIN, Pin.OUT)
button = Pin(BUTTON_PIN, Pin.IN, Pin.PULL_UP)

turn_on_lights(led_pin)


def on_button(_pin):
    global pending_toggle, _last_irq_ms
    now = time.ticks_ms()
    if time.ticks_diff(now, _last_irq_ms) < DEBOUNCE_MS:
        return
    _last_irq_ms = now
    pending_toggle = True


button.irq(trigger=Pin.IRQ_FALLING, handler=on_button)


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


def start_ap():
    ap = network.WLAN(network.AP_IF)
    ap.active(True)
    ap.config(essid=DEVICE_NAME)
    print("AP started:", DEVICE_NAME)


def setup_mode():
    start_ap()
    webserver.start()
    # KEEP: go to http://192.168.4.1 in browser to reach html setup form


def wait_interruptible(ms):
    """Sleep in short slices so a button press is noticed between polls."""
    end = time.ticks_add(time.ticks_ms(), ms)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        if pending_toggle:
            return
        time.sleep_ms(50)


def run_loop():
    global pending_toggle, mode

    previous_score = None
    print("Mode:", mode)

    while True:
        if pending_toggle:
            pending_toggle = False
            if mode == "always on":
                mode = "goal"
                previous_score = None
                activate_goal_mode(led_pin)
            else:
                mode = "always on"
            turn_on_lights(led_pin)
            print("Mode:", mode)

        if mode != "goal":
            wait_interruptible(200)
            continue

        try:
            current_score = get_team_score(URL=URL, team=TEAM)
            print("Current score:", current_score)

            if previous_score is None:
                previous_score = current_score
            elif current_score is not None and current_score != previous_score:
                activate_goal_mode(led_pin)
                turn_on_lights(led_pin)
                previous_score = current_score
        except Exception as e:
            print("Error:", e)

        wait_interruptible(POLL_MS)


wifi = load_wifi()

if wifi:
    print("Trying saved WiFi...")
    if connect(wifi["ssid"], wifi["password"]):
        print("WiFi connected")
        run_loop()
    else:
        print("WiFi failed, entering setup")
        setup_mode()
else:
    print("No WiFi saved, entering setup")
    setup_mode()
