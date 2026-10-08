import urequests
import time

def get_team_score(URL, team):
    response = urequests.get(URL)
    data = response.json()
    response.close()

    games = data['games']
  
    if not games:
      print(f"No game from {team} today.")
      return None
      
    latest_game = data['games'][0]

    if latest_game['awayTeam']['abbrev'] == team:
        return latest_game['awayTeam']['score']
    else:
        return latest_game['homeTeam']['score']

def turn_on_goal_horn(buzzer, goal_led):
  print("GOAL!!! 🚨")
  goal_led.on()
  # Turn buzzer ON
  buzzer.freq(2000)     # 2 kHz tone
  buzzer.duty(512)      # 50% duty (0–1023)
  time.sleep(1)
  goal_led.off()
  buzzer.duty(0)
  time.sleep(1)
  