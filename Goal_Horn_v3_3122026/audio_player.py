import uos
import time
from machine import Pin, SPI, I2S, SDCard

# import sdcard


# Onboard Nano ESP32 RGB (active-low). Some boards swap green/blue — swap G/B if wrong.
ONBOARD_RGB_R = 46
ONBOARD_RGB_G = 0
ONBOARD_RGB_B = 45
_RGB_OFF = 1
_RGB_ON = 0

_rgb_pins = None


def _rgb():
    global _rgb_pins
    if _rgb_pins is None:
        _rgb_pins = (
            Pin(ONBOARD_RGB_R, Pin.OUT),
            Pin(ONBOARD_RGB_G, Pin.OUT),
            Pin(ONBOARD_RGB_B, Pin.OUT),
        )
    return _rgb_pins


def _onboard_rgb_all_off():
    r, g, b = _rgb()
    r.value(_RGB_OFF)
    g.value(_RGB_OFF)
    b.value(_RGB_OFF)


def _onboard_rgb_blink(channel, times=3, on_ms=175, off_ms=175):
    r, g, b = _rgb()
    ch = {"r": r, "g": g, "b": b}[channel]
    others = [p for p in (r, g, b) if p is not ch]
    for _ in range(times):
        for p in others:
            p.value(_RGB_OFF)
        ch.value(_RGB_ON)
        time.sleep_ms(on_ms)
        _onboard_rgb_all_off()
        time.sleep_ms(off_ms)


# --- Pin configuration (adjust to match your wiring) ---

# SPI bus used for the WWZMDiB microSD module
SD_SPI_ID = 1
SD_SCK_PIN = 48
SD_MOSI_PIN = 38
SD_MISO_PIN = 47
SD_CS_PIN = 18

# I2S configuration for the MAX98357A amplifier
I2S_ID = 0
I2S_BCK_PIN = 2
I2S_LRCK_PIN = 3
I2S_DATA_PIN = 7
I2S_SAMPLE_RATE = 44100  # make your WAV use this sample rate 22050, 44100


class AudioPlayer:
    """
    Handles SD card mounting and WAV playback over I2S to the MAX98357A.
    """

    def __init__(self):
        self.mount_point = "/sd"
        print("Initializing SD card...")
        self._init_sd()
        print("Initializing I2S...")
        self._init_i2s()
        print("Audio player initialized")

    # --- Public API ---

    def play_wav(self, path="/sd/det_goal.wav"):
        """
        Play a 16-bit mono PCM WAV file over I2S.
        Blocks until playback has finished.
        """
        try:
            f = open(path, "rb")
        except OSError as e:
            print("Failed to open WAV file:", e)
            return

        try:
            header = f.read(44)
            if len(header) < 44:
                print("WAV header too short")
                f.close()
                return

            # Basic RIFF/WAVE checks
            if header[0:4] != b"RIFF" or header[8:12] != b"WAVE":
                print("Not a valid WAV file")
                f.close()
                return

            # Audio format fields (little-endian)
            audio_format = int.from_bytes(header[20:22], "little")
            num_channels = int.from_bytes(header[22:24], "little")
            sample_rate = int.from_bytes(header[24:28], "little")
            bits_per_sample = int.from_bytes(header[34:36], "little")

            if audio_format != 1:
                print("Unsupported WAV format (need PCM)")
                f.close()
                return
            if num_channels != 1:
                print("Unsupported channel count (need mono)")
                f.close()
                return
            if bits_per_sample != 16:
                print("Unsupported bit depth (need 16-bit)")
                f.close()
                return
            if sample_rate != I2S_SAMPLE_RATE:
                print("Warning: WAV sample rate", sample_rate, "!= I2S rate", I2S_SAMPLE_RATE)

            buf = bytearray(1024)
            mv = memoryview(buf)

            while True:
                n = f.readinto(buf)
                if n == 0:
                    break

                total_written = 0
                while total_written < n:
                    written = self.i2s.write(mv[total_written:n])
                    if written is None:
                        # I2S buffer full, try again
                        continue
                    total_written += written

        except Exception as e:
            print("Error during WAV playback:", e)
        finally:
            f.close()

    # --- Internal helpers ---

    def _init_sd(self):
        # Set up SPI and mount the SD card at /sd
        # spi = SPI(
        #     SD_SPI_ID,
        #     baudrate=200_000, # was 1_000_000
        #     polarity=0,
        #     phase=0,
        #     sck=Pin(SD_SCK_PIN),
        #     mosi=Pin(SD_MOSI_PIN),
        #     miso=Pin(SD_MISO_PIN),
        # )

        sd = SDCard(slot=2, sck=Pin(SD_SCK_PIN), mosi=Pin(SD_MOSI_PIN), miso=Pin(SD_MISO_PIN), cs=Pin(SD_CS_PIN))

        try:
            uos.mount(sd, self.mount_point)
        except OSError as e:
            # Already mounted or other mount error
            print("SD mount warning:", e)

        try:
            uos.listdir(self.mount_point)
        except OSError:
            return
        _onboard_rgb_blink("g", 3)
        _onboard_rgb_all_off()

    def _init_i2s(self):
        # Configure I2S for 16-bit mono playback to MAX98357A
        self.i2s = I2S(
            I2S_ID,
            sck=Pin(I2S_BCK_PIN),
            ws=Pin(I2S_LRCK_PIN),
            sd=Pin(I2S_DATA_PIN),
            mode=I2S.TX,
            bits=16,
            format=I2S.MONO,
            rate=I2S_SAMPLE_RATE,
            ibuf=40000,
        )
        _onboard_rgb_blink("r", 2)
        _onboard_rgb_all_off()

