# RallyFrame

An NHL goal horn: an Arduino Nano ESP32 running MicroPython flashes LED lights and plays a horn sound on a speaker whenever the chosen team scores.

## Layout

- `microcontroller/goal_horn/` - board code
  - `Goal_Horn_v4_090426/` - current version; make changes here
  - `Goal_Horn_v2/`, `Goal_Horn_v3_3122026/` - older versions, for reference only
- `server/` - `fake_nhl_server.js`, a Node.js/Express fake NHL API for testing without a live game (`npm start`)

## How v4 works

- `main.py` - loads saved Wi-Fi, then polls the NHL API (`api-web.nhle.com/v1/club-schedule/{TEAM}/week/now`). A goal is an increase in the team's score. The team is `TEAM` (currently `DET`).
- A button toggles between "always on" (solid red, no polling) and "goal" mode.
- Polling is every 5 s when the game is `PRE`, `LIVE` or `CRIT`, otherwise every 60 s.
- `sound_light_logic.py` - 60-LED NeoPixel strip and a DFPlayer that drives the speaker. The goal sequence lasts 15 s.
- `wifi.py`, `config.py`, `webserver.py`, `wifi.html` - Wi-Fi setup. With no working credentials the board starts an access point and serves a form at `http://192.168.4.1`.
- `dfplayer` is imported but is not in the v4 folder, so it has to be on the board already.

## Wiring

MicroPython on this board is used with ESP32 GPIO numbers in this code, not the `D` labels printed on the board.

| Part | GPIO | Board label |
|---|---|---|
| Button (pull-up, pressed = low) | 7 | D4 |
| LED strip data | 8 | D5 |
| DFPlayer TX (from the ESP32) | 17 | D8 |
| DFPlayer RX (to the ESP32) | 10 | D7 |

The onboard RGB LED is GPIO 46 (red), 0 (green), 45 (blue), and is active low.

## Coding notes

- Write MicroPython, not CPython or Arduino C++. Use `ujson`, `urequests` and `machine`.
- Use `time.ticks_ms()` with `time.ticks_diff()` for timing.
- Memory is limited: close HTTP responses and call `gc.collect()` after parsing large ones.
- Code can only be truly tested on the board. Say so when a change has not been run on hardware.
- `wifi.json` holds real Wi-Fi credentials. Don't print, copy or commit it.

## Reference

`docs/micropython_reference.md` is Arduino's MicroPython reference. Read it only when you need to check an API. It is general to several boards and has some mistakes, so prefer what already works in this code.
