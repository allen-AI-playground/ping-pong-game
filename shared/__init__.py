"""
Shared module for the multiplayer Ping Pong game.
Contains the GameState, constants, and serialization logic
used by both the server and client.
"""

from shared.game_state import GameState
from shared.constants import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    PADDLE_SPEED,
    PADDLE_HEIGHT,
    PADDLE_WIDTH,
    BALL_SPEED,
    BALL_RADIUS,
    TICK_RATE,
    DEFAULT_HOST,
    DEFAULT_PORT,
    MAX_PLAYERS,
)

__all__ = [
    "GameState",
    "SCREEN_WIDTH",
    "SCREEN_HEIGHT",
    "PADDLE_SPEED",
    "PADDLE_HEIGHT",
    "PADDLE_WIDTH",
    "BALL_SPEED",
    "BALL_RADIUS",
    "TICK_RATE",
    "DEFAULT_HOST",
    "DEFAULT_PORT",
    "MAX_PLAYERS",
]
