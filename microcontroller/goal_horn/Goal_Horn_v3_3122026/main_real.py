import network
from wifi import connect, refresh_sta_led
from config import load_wifi
import webserver
import goal_horn_logic as ghl
from machine import Pin
import time

import audio_player


DEVICE_NAME = "Todds-Goal-Horn-Setup"


def start_ap():
    ap = network.WLAN(network.AP_IF)
    ap.active(True)
    ap.config(essid=DEVICE_NAME)
    print("AP started:", DEVICE_NAME)


def setup_mode():
    start_ap()
    webserver.start()
    # go to http://192.168.4.1 in browser to reach html setup form


def normal_mode():
    print("Running normal application...")
    TEAM = "OTT"
    URL = f"https://api-web.nhle.com/v1/club-schedule/{TEAM}/week/now"

    # set led pin
    goal_led = Pin(9, Pin.OUT)

    # initialize audio player (SD + I2S)
    player = audio_player.AudioPlayer()
    refresh_sta_led()

    previous_score = None  # no score yet

    while True:
        try:
            current_score = ghl.get_team_score(URL=URL, team=TEAM)
            print("Current score:", current_score)

            if previous_score is None:
                # first run, just store the score
                previous_score = current_score

            elif current_score != previous_score:
                # score changed -> play goal horn once
                ghl.turn_on_goal_horn(play_audio=player.play_wav, goal_led=goal_led)
                previous_score = current_score

        except Exception as e:
            print("Error:", e)

        time.sleep(15)  # check every 15 seconds


wifi = load_wifi()

if wifi:
    print("Trying saved WiFi...")
    if connect(wifi["ssid"], wifi["password"]):
        normal_mode()
    else:
        print("WiFi failed, entering setup")
        setup_mode()
else:
    print("No WiFi saved, entering setup")
    setup_mode()
