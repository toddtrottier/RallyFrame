/**
 * Fake NHL API for testing the goal horn when no game is on.
 *
 * Run it on the PC with `npm start`, then switch the board into "goal" mode
 * with the button. The board looks for this server each time it enters goal mode.
 */
import readline from "node:readline";
import express from "express";

const PORT = 8000; // must match TEST_SERVER_PORT in the board's main.py
const PING_REPLY = "rallyframe-test-server"; // main.py looks for this text
const STATES = ["FUT", "PRE", "LIVE", "CRIT", "FINAL", "OFF"];

const HELP = `Commands:
  goal          our team scores (horn should fire)
  undo          take a goal away (horn should not fire)
  opp           the opponent scores (horn should not fire)
  state LIVE    set the game state: ${STATES.join(", ")}
  newgame       switch to a different game with a higher score (should not fire)
  nogame        toggle having no games this week
  error         make the next poll fail
  status        show the current game
  help          show this list
  quit          stop the server`;

const game = {
  id: 9999000001, // not a real NHL id, so the board sees a new game
  state: "LIVE",
  score: 0,
  opp: 0,
  noGame: false,
  failNext: false,
};

let lastSent = null;

function describe() {
  if (game.noGame) return "no games this week";
  return `game ${game.id}  ${game.state}  us ${game.score} - ${game.opp} them`;
}

function schedule(team) {
  if (game.noGame) return { games: [] };
  const us = { abbrev: team };
  const them = { abbrev: "TST" };
  // The real API leaves the score out until a game has started.
  if (game.state !== "FUT" && game.state !== "PRE") {
    us.score = game.score;
    them.score = game.opp;
  }
  return {
    games: [{ id: game.id, gameState: game.state, awayTeam: them, homeTeam: us }],
  };
}

/** Apply one typed command and return the text to show. */
function runCommand(line) {
  const [name, ...args] = line.toLowerCase().split(/\s+/);
  switch (name) {
    case "goal":
      game.score += 1;
      break;
    case "undo":
      game.score = Math.max(0, game.score - 1);
      break;
    case "opp":
      game.opp += 1;
      break;
    case "state": {
      const state = args[0]?.toUpperCase();
      if (args.length !== 1 || !STATES.includes(state)) {
        return `Use: state ${STATES.join("|")}`;
      }
      game.state = state;
      break;
    }
    case "newgame":
      game.id += 1;
      game.score += 1;
      game.opp = 0;
      game.state = "LIVE";
      game.noGame = false;
      break;
    case "nogame":
      game.noGame = !game.noGame;
      break;
    case "error":
      game.failNext = true;
      return "The next poll will fail.";
    case "help":
      return HELP;
    case "status":
      break;
    default:
      return "Unknown command. Type help for the list.";
  }
  return `Now: ${describe()}`;
}

const app = express();

app.get("/rallyframe-ping", (req, res) => {
  console.log("Board connected.");
  lastSent = null;
  res.type("text").send(PING_REPLY);
});

app.get("/v1/club-schedule/:team/week/now", (req, res) => {
  if (game.failNext) {
    game.failNext = false;
    console.log("Board polled: sent an error");
    res.status(500).type("text").send("Simulated server error");
    return;
  }
  res.json(schedule(req.params.team.toUpperCase()));
  // Only report polls that told the board something new.
  const summary = describe();
  if (summary !== lastSent) {
    lastSent = summary;
    console.log("Board polled:", summary);
  }
});

const server = app.listen(PORT, "0.0.0.0");

server.on("error", (err) => {
  if (err.code === "EADDRINUSE") {
    console.error(`Port ${PORT} is already in use. Is the server already running?`);
  } else {
    console.error("Could not start the server:", err.message);
  }
  process.exit(1);
});

server.on("listening", () => {
  console.log(`Fake NHL server running on port ${PORT}.`);
  console.log(HELP);
  console.log("Now:", describe());

  const input = readline.createInterface({ input: process.stdin });
  input.on("line", (line) => {
    const text = line.trim();
    if (["quit", "exit"].includes(text.toLowerCase())) input.close();
    else if (text) console.log(runCommand(text));
  });
  input.on("close", () => {
    console.log("Server stopped. The board uses the real NHL API next time it enters goal mode.");
    process.exit(0);
  });
});
