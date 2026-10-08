import time
from machine import Pin

from audio_player import AudioPlayer
import goal_horn_logic as ghl
import bootlog


# Adjust these if you want multiple plays when testing.
PLAY_COUNT = 1        # number of times to play the horn
DELAY_BETWEEN = 5     # seconds between plays


def main():
    print("Starting goal horn test...")

    # Use the same LED pin as the main application
    goal_led = Pin(9, Pin.OUT)

    # Initialize audio system (SD card + I2S)
    player = AudioPlayer()

    print("Goal horn will play", PLAY_COUNT, "time(s).")

    for i in range(PLAY_COUNT):
        if PLAY_COUNT > 1:
            print("Play", i + 1, "of", PLAY_COUNT)

        # This reuses the real goal horn logic
        ghl.turn_on_goal_horn(play_audio=player.play_wav, goal_led=goal_led)

        if i < PLAY_COUNT - 1:
            print("Waiting", DELAY_BETWEEN, "second(s) before next play...")
            time.sleep(DELAY_BETWEEN)

    print("Goal horn test complete.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        bootlog.log_exception(e)
        raise  # optional: or just pass to avoid reboot loops

