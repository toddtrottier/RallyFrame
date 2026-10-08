import neopixel
from dfplayer import DFPlayer

NUM_LEDS = 60
RED = (255, 0, 0)

def turn_on_lights(pin):
    np = neopixel.NeoPixel(pin, NUM_LEDS)
    np.fill(RED)
    np.write()

def turn_off_lights(pin):
    np = neopixel.NeoPixel(pin, NUM_LEDS)
    np.fill(0,0,0)
    np.write()

def activate_goal_mode(led_pin):
    '''
    lights snake and horn plays
    '''
    # play audio
    df=DFPlayer(uart_id=0,tx_pin_id=17,rx_pin_id=10)
    #wait some time till the DFPlayer is ready
    time.sleep(0.2)
    #change the volume (0-30). The DFPlayer doesn't remember these settings
    df.volume(25)
    time.sleep(0.2)
    #play file ./01/001.mp3
    df.play(1,1)