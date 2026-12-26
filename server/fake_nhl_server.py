"""Fake NHL API for testing the goal horn when no game is on.

Run it on the PC, then switch the board into "goal" mode with the button.
The board looks for this server each time it enters goal mode.
Uses only the Python standard library.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8000  # must match TEST_SERVER_PORT in the board's main.py
PING_PATH = "/rallyframe-ping"
PING_REPLY = "rallyframe-test-server"
STATES = ("FUT", "PRE", "LIVE", "CRIT", "FINAL", "OFF")

HELP = """Commands:
  goal          our team scores (horn should fire)
  undo          take a goal away (horn should not fire)
  opp           the opponent scores (horn should not fire)
  state LIVE    set the game state: FUT, PRE, LIVE, CRIT, FINAL, OFF
  newgame       switch to a different game with a higher score (should not fire)
  nogame        toggle having no games this week
  error         make the next poll fail
  status        show the current game
  help          show this list
  quit          stop the server"""


class Game:
    def __init__(self):
        self.lock = threading.Lock()
        self.id = 9999000001  # not a real NHL id, so the board sees a new game
        self.state = "LIVE"
        self.score = 0
        self.opp = 0
        self.no_game = False
        self.fail_next = False

    def describe(self):
        if self.no_game:
            return "no games this week"
        return f"game {self.id}  {self.state}  us {self.score} - {self.opp} them"

    def schedule(self, team):
        if self.no_game:
            return {"games": []}
        us = {"abbrev": team}
        them = {"abbrev": "TST"}
        # The real API leaves the score out until a game has started.
        if self.state not in ("FUT", "PRE"):
            us["score"] = self.score
            them["score"] = self.opp
        return {"games": [{"id": self.id, "gameState": self.state,
                           "awayTeam": them, "homeTeam": us}]}

    def command(self, line):
        """Apply one typed command and return the text to show."""
        words = line.lower().split()
        name, args = words[0], words[1:]
        with self.lock:
            if name == "goal":
                self.score += 1
            elif name == "undo":
                self.score = max(0, self.score - 1)
            elif name == "opp":
                self.opp += 1
            elif name == "state":
                if len(args) != 1 or args[0].upper() not in STATES:
                    return "Use: state " + "|".join(STATES)
                self.state = args[0].upper()
            elif name == "newgame":
                self.id += 1
                self.score += 1
                self.opp = 0
                self.state = "LIVE"
                self.no_game = False
            elif name == "nogame":
                self.no_game = not self.no_game
            elif name == "error":
                self.fail_next = True
                return "The next poll will fail."
            elif name == "help":
                return HELP
            elif name != "status":
                return "Unknown command. Type help for the list."
            return "Now: " + self.describe()


game = Game()
_last_sent = None


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        global _last_sent
        parts = self.path.strip("/").split("/")

        if self.path == PING_PATH:
            print("Board connected.")
            _last_sent = None
            self.reply(200, PING_REPLY, "text/plain")
        elif len(parts) == 5 and parts[:2] == ["v1", "club-schedule"] and parts[3:] == ["week", "now"]:
            with game.lock:
                fail, game.fail_next = game.fail_next, False
                body = json.dumps(game.schedule(parts[2].upper()))
                summary = game.describe()
            if fail:
                print("Board polled: sent an error")
                self.reply(500, "Simulated server error", "text/plain")
                return
            self.reply(200, body, "application/json")
            # Only report polls that told the board something new.
            if summary != _last_sent:
                _last_sent = summary
                print("Board polled:", summary)
        else:
            self.reply(404, "Not found", "text/plain")

    def reply(self, status, text, content_type):
        body = text.encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # the default log line for every poll would bury the prompt


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False  # on Windows, True would let two copies run at once


def main():
    server = Server(("0.0.0.0", PORT), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"Fake NHL server running on port {PORT}.")
    print(HELP)
    print("Now:", game.describe())
    try:
        while True:
            line = input().strip()
            if line.lower() in ("quit", "exit"):
                break
            if line:
                print(game.command(line))
    except (EOFError, KeyboardInterrupt):
        pass
    server.shutdown()
    print("Server stopped. The board uses the real NHL API next time it enters goal mode.")


if __name__ == "__main__":
    main()
