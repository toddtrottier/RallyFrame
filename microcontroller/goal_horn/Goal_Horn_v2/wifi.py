import network
import time
from machine import Pin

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
