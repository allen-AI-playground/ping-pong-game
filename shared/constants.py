"""
Shared constants and configuration for the Ping Pong game.

All positional values use a normalised 0-100 coordinate system so that
the game logic is resolution-independent.  The client maps these
coordinates onto its actual screen dimensions.
"""

# --- Virtual playing field (normalised units) --------------------------
SCREEN_WIDTH: float = 100.0
SCREEN_HEIGHT: float = 100.0

# --- Paddle settings ---------------------------------------------------
PADDLE_SPEED: float = 2.0       # units per tick
PADDLE_HEIGHT: float = 20.0     # height in normalised units
PADDLE_WIDTH: float = 2.0       # width in normalised units

# --- Ball settings ------------------------------------------------------
BALL_SPEED: float = 1.5         # units per tick (initial speed)
BALL_RADIUS: float = 1.0        # radius in normalised units

# --- Network settings ---------------------------------------------------
DEFAULT_HOST: str = "127.0.0.1"
DEFAULT_PORT: int = 5555
TICK_RATE: int = 60              # server ticks per second

# --- Game rules ---------------------------------------------------------
MAX_PLAYERS: int = 2
WINNING_SCORE: int = 11
