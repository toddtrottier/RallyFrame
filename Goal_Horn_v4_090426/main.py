import time
import webserver
import network
import urequests
from machine import Pin
from config import load_wifi
from wifi import connect
from sound_light_logic import turn_on_lights


'''
device has the following modes, toggled by a button
- always on: lights are on always, no horn
- goal mode: lights are on, when goal is scored the lights flash and horn plays
'''

DEVICE_NAME = "Todds-Goal-Horn-Setup"
mode = "always on"

# set led pin
led_pin = Pin(9, Pin.OUT)

# turn on lights
turn_on_lights(led_pin)

wifi = load_wifi()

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
    # go to http://192.168.4.1 in browser to reach html setup form


if wifi:
    print("Trying saved WiFi...")
    if connect(wifi["ssid"], wifi["password"]):
        print("WiFi connected")
    else:
        print("WiFi failed, entering setup")
        setup_mode()
else:
    print("No WiFi saved, entering setup")
    setup_mode()

