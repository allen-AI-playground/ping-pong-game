"""
GameState – authoritative game state for the Ping Pong server.

The state is updated every server tick.  Clients send their input
(``{"up": bool, "down": bool}``), and the server feeds both players'
inputs into ``GameState.update()``.  After each update the state can
be serialised with ``GameState.serialize()`` and broadcast to every
connected client.

Coordinate system
-----------------
* ``(0, 0)`` is the **top-left** corner.
* ``x`` grows to the right, ``y`` grows downward.
* Paddle 1 is on the **left** edge (``x = 0``).
* Paddle 2 is on the **right** edge (``x = width - paddle_width``).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict

from shared.constants import (
    BALL_SPEED,
    PADDLE_HEIGHT,
    PADDLE_SPEED,
    PADDLE_WIDTH,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    WINNING_SCORE,
)


@dataclass
class GameState:
    """Full mutable state of a single Ping Pong match."""

    # Paddle y-positions (top edge of the paddle)
    paddle1_y: float = (SCREEN_HEIGHT - PADDLE_HEIGHT) / 2
    paddle2_y: float = (SCREEN_HEIGHT - PADDLE_HEIGHT) / 2

    # Ball position (centre)
    ball_x: float = SCREEN_WIDTH / 2
    ball_y: float = SCREEN_HEIGHT / 2

    # Ball velocity
    ball_dx: float = BALL_SPEED
    ball_dy: float = BALL_SPEED

    # Scores
    score1: int = 0
    score2: int = 0

    # Whether the match has ended
    game_over: bool = False
    winner: int = 0  # 0 = no winner yet, 1 or 2

    # --- configuration (not serialised to clients) ----------------------
    paddle_speed: float = field(default=PADDLE_SPEED, repr=False)
    paddle_height: float = field(default=PADDLE_HEIGHT, repr=False)
    paddle_width: float = field(default=PADDLE_WIDTH, repr=False)
    width: float = field(default=SCREEN_WIDTH, repr=False)
    height: float = field(default=SCREEN_HEIGHT, repr=False)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def update(self, inputs1: Dict[str, Any], inputs2: Dict[str, Any]) -> None:
        """Advance the simulation by one tick.

        Parameters
        ----------
        inputs1:
            Player 1 input, e.g. ``{"up": True, "down": False}``.
        inputs2:
            Player 2 input, same format.
        """
        if self.game_over:
            return

        self._update_paddle(1, inputs1)
        self._update_paddle(2, inputs2)
        self._update_ball()
        self._check_scoring()

    def serialize(self) -> str:
        """Return a JSON string of the client-visible state."""
        return json.dumps(
            {
                "paddle1_y": round(self.paddle1_y, 4),
                "paddle2_y": round(self.paddle2_y, 4),
                "ball_x": round(self.ball_x, 4),
                "ball_y": round(self.ball_y, 4),
                "score1": self.score1,
                "score2": self.score2,
                "game_over": self.game_over,
                "winner": self.winner,
            }
        )

    @staticmethod
    def deserialize(data: str) -> Dict[str, Any]:
        """Parse a serialised state string into a dict.

        This is a convenience helper for clients.
        """
        return json.loads(data)

    def reset(self) -> None:
        """Reset the entire game state for a new match."""
        self.paddle1_y = (self.height - self.paddle_height) / 2
        self.paddle2_y = (self.height - self.paddle_height) / 2
        self._reset_ball()
        self.score1 = 0
        self.score2 = 0
        self.game_over = False
        self.winner = 0

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _update_paddle(self, player: int, inputs: Dict[str, Any]) -> None:
        dy = 0.0
        if inputs.get("up"):
            dy -= self.paddle_speed
        if inputs.get("down"):
            dy += self.paddle_speed

        if player == 1:
            self.paddle1_y = self._clamp_paddle(self.paddle1_y + dy)
        else:
            self.paddle2_y = self._clamp_paddle(self.paddle2_y + dy)

    def _clamp_paddle(self, y: float) -> float:
        return max(0.0, min(self.height - self.paddle_height, y))

    def _update_ball(self) -> None:
        self.ball_x += self.ball_dx
        self.ball_y += self.ball_dy

        # --- Top / bottom wall bounce -----------------------------------
        if self.ball_y <= 0:
            self.ball_y = -self.ball_y  # reflect position
            self.ball_dy = abs(self.ball_dy)
        elif self.ball_y >= self.height:
            self.ball_y = 2 * self.height - self.ball_y
            self.ball_dy = -abs(self.ball_dy)

        # --- Paddle 1 (left) collision ----------------------------------
        if (
            self.ball_dx < 0
            and self.ball_x <= self.paddle_width
            and self.paddle1_y <= self.ball_y <= self.paddle1_y + self.paddle_height
        ):
            self.ball_x = self.paddle_width
            self.ball_dx = abs(self.ball_dx)

        # --- Paddle 2 (right) collision ---------------------------------
        if (
            self.ball_dx > 0
            and self.ball_x >= self.width - self.paddle_width
            and self.paddle2_y <= self.ball_y <= self.paddle2_y + self.paddle_height
        ):
            self.ball_x = self.width - self.paddle_width
            self.ball_dx = -abs(self.ball_dx)

    def _check_scoring(self) -> None:
        scored = False

        if self.ball_x < 0:
            self.score2 += 1
            scored = True
        elif self.ball_x > self.width:
            self.score1 += 1
            scored = True

        if scored:
            self._reset_ball()
            self._check_winner()

    def _reset_ball(self) -> None:
        self.ball_x = self.width / 2
        self.ball_y = self.height / 2
        # Serve towards the player who just scored against
        self.ball_dx = BALL_SPEED if self.ball_dx < 0 else -BALL_SPEED
        self.ball_dy = BALL_SPEED

    def _check_winner(self) -> None:
        if self.score1 >= WINNING_SCORE:
            self.game_over = True
            self.winner = 1
        elif self.score2 >= WINNING_SCORE:
            self.game_over = True
            self.winner = 2
