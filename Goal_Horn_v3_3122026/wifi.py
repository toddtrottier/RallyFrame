import network
import time
from machine import Pin

# Match audio_player onboard RGB (Nano ESP32; active-low).
_ONBOARD_RGB_R = 46
_ONBOARD_RGB_G = 0
_ONBOARD_RGB_B = 45
_RGB_OFF = 1
_RGB_ON = 0


def refresh_sta_led():
    r = Pin(_ONBOARD_RGB_R, Pin.OUT)
    g = Pin(_ONBOARD_RGB_G, Pin.OUT)
    b = Pin(_ONBOARD_RGB_B, Pin.OUT)
    r.value(_RGB_OFF)
    g.value(_RGB_OFF)
    wlan = network.WLAN(network.STA_IF)
    b.value(_RGB_ON if wlan.isconnected() else _RGB_OFF)


def connect(ssid, password, timeout=10):
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    time.sleep(0.5)
    wlan.connect(ssid, password)
    # set onboard blue rgb to var and turn it off initially
    blue_rgb = Pin(45, Pin.OUT)
    blue_rgb.value(1)

    start = time.time()
    while not wlan.isconnected():
        if time.time() - start > timeout:
            return False
        time.sleep(0.5)

    print("Connected:", wlan.ifconfig())
    # turn on blue rgb to show wifi connected
    blue_rgb.value(0)
    return True
