import gc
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
LIVE_POLL_MS = 5000
IDLE_POLL_MS = 60000
# NHL gameState values: FUT, PRE, LIVE, CRIT, FINAL, OFF
FAST_STATES = ("PRE", "LIVE", "CRIT")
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


def get_team_game(url, team):
    """Return (game_id, game_state, score) for today's/next game, or (None, None, None).

    week/now is a rolling 7-day window starting today, so games[0] is
    today's game or the next upcoming one. FUT games have no score key.
    """
    response = urequests.get(url)
    try:
        data = response.json()
    finally:
        response.close()

    games = data.get("games")
    if not games:
        print(f"No game for {team} this week.")
        return None, None, None

    game = games[0]
    side = "awayTeam" if game["awayTeam"]["abbrev"] == team else "homeTeam"
    result = (game.get("id"), game.get("gameState"), game[side].get("score"))

    data = None
    gc.collect()
    return result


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
    current_game_id = None
    poll_ms = IDLE_POLL_MS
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
            game_id, state, current_score = get_team_game(URL, TEAM)

            if game_id != current_game_id:
                # New game in the window: rebase so it can't fire spuriously.
                current_game_id = game_id
                previous_score = None

            poll_ms = LIVE_POLL_MS if state in FAST_STATES else IDLE_POLL_MS
            print("Game:", game_id, "State:", state, "Score:", current_score, "Next poll ms:", poll_ms)

            if current_score is not None:
                if previous_score is not None and current_score > previous_score:
                    activate_goal_mode(led_pin)
                    turn_on_lights(led_pin)
                # Also rebases on overturned goals (score decrease).
                previous_score = current_score
        except Exception as e:
            poll_ms = min(poll_ms * 2, IDLE_POLL_MS)
            print("Error:", e, "- retrying in", poll_ms, "ms")

        wait_interruptible(poll_ms)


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
