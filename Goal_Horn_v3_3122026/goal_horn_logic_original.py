import urequests
import neopixel
import machine
import time
import _thread

led_active = True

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

def goal_light_show(goal_led, on_ms=200, off_ms=150):
    global led_active
    led_active = True
    RED = (255, 0, 0)
    OFF = (0, 0, 0)
    NUM_LEDS = 60
    np = neopixel.NeoPixel(goal_led, NUM_LEDS)

    # Keep flashing for as long as audio is playing
    while led_active:
        for i in range(NUM_LEDS):
            np[i] = RED
        np.write()
        time.sleep_ms(on_ms)

        if not led_active:
            break

        for i in range(NUM_LEDS):
            np[i] = OFF
        np.write()
        time.sleep_ms(off_ms)

    # Ensure LEDs are off when done
    for i in range(NUM_LEDS):
        np[i] = OFF
    np.write()

def turn_on_goal_horn(play_audio, goal_led, wav_path="/sd/det_goal.wav"):
    """
    Turn on the goal horn by playing a WAV file through the speaker
    and lighting the goal LED for the duration of playback.
    """

    global led_active
    print("GOAL!!! 🚨")

    _thread.start_new_thread(goal_light_show, (goal_led,))

    try:
        play_audio(wav_path)
    except Exception as e:
        print("Audio playback failed:", e)
    finally:
        led_active = False  # Signal the LED thread to stop when audio ends



