"""Core ping pong game physics and state management.

This module is intentionally decoupled from networking and UI concerns.
It provides a deterministic state container and update loop for the game.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final


@dataclass(slots=True)
class GameState:
    """Mutable ping pong game state with deterministic update logic.

    The update loop runs in O(1) time and O(1) space per frame because it
    performs a constant amount of arithmetic and collision checks.
    """

    field_width: float = 800.0
    field_height: float = 400.0
    paddle_width: float = 10.0
    paddle_height: float = 80.0
    paddle_offset: float = 30.0
    ball_size: float = 10.0
    paddle_speed: float = 300.0
    initial_ball_speed_x: float = 250.0
    initial_ball_speed_y: float = 120.0
    max_bounce_angle: float = 0.9

    player1_paddle_y: float = field(init=False)
    player2_paddle_y: float = field(init=False)
    ball_x: float = field(init=False)
    ball_y: float = field(init=False)
    ball_velocity_x: float = field(init=False)
    ball_velocity_y: float = field(init=False)
    player1_score: int = field(default=0, init=False)
    player2_score: int = field(default=0, init=False)

    _INPUT_MIN: Final[float] = -1.0
    _INPUT_MAX: Final[float] = 1.0

    def __post_init__(self) -> None:
        self._validate_dimensions()
        self.reset()

    def reset(self) -> None:
        """Reset paddles and ball to their starting positions.

        Scores are preserved to allow resetting rounds after a point.
        """
        center_paddle_y = (self.field_height - self.paddle_height) / 2.0
        self.player1_paddle_y = center_paddle_y
        self.player2_paddle_y = center_paddle_y
        self._reset_ball(direction=1.0)

    def update(self, delta_time: float, player1_input: float, player2_input: float) -> int:
        """Advance the game simulation by ``delta_time`` seconds.

        Args:
            delta_time: Elapsed time in seconds. Must be non-negative.
            player1_input: Movement input in [-1.0, 1.0]. Negative moves up,
                positive moves down.
            player2_input: Movement input in [-1.0, 1.0]. Negative moves up,
                positive moves down.

        Returns:
            0 if no player scored during this update, 1 if player 1 scored,
            and 2 if player 2 scored.

        Raises:
            ValueError: If ``delta_time`` is negative or an input is outside
                the supported range.
        """
        if delta_time < 0:
            raise ValueError("delta_time must be non-negative")

        player1_direction = self._validate_input(player1_input, "player1_input")
        player2_direction = self._validate_input(player2_input, "player2_input")

        if self._is_ball_past_left_boundary():
            self.player2_score += 1
            self._reset_ball(direction=-1.0)
            return 2
        if self._is_ball_past_right_boundary():
            self.player1_score += 1
            self._reset_ball(direction=1.0)
            return 1
        if delta_time == 0:
            return 0

        self.player1_paddle_y = self._clamp_paddle(
            self.player1_paddle_y + player1_direction * self.paddle_speed * delta_time
        )
        self.player2_paddle_y = self._clamp_paddle(
            self.player2_paddle_y + player2_direction * self.paddle_speed * delta_time
        )

        self.ball_x += self.ball_velocity_x * delta_time
        self.ball_y += self.ball_velocity_y * delta_time

        self._handle_wall_collisions()
        self._handle_paddle_collisions()

        return self._handle_scoring()

    def _validate_dimensions(self) -> None:
        positive_values = {
            "field_width": self.field_width,
            "field_height": self.field_height,
            "paddle_width": self.paddle_width,
            "paddle_height": self.paddle_height,
            "paddle_offset": self.paddle_offset,
            "ball_size": self.ball_size,
            "paddle_speed": self.paddle_speed,
            "initial_ball_speed_x": self.initial_ball_speed_x,
        }
        for name, value in positive_values.items():
            if value <= 0:
                raise ValueError(f"{name} must be positive")

        if self.field_height < self.paddle_height:
            raise ValueError("field_height must be at least paddle_height")
        if self.field_width <= (2 * self.paddle_offset) + (2 * self.paddle_width):
            raise ValueError("field_width is too small for paddle placement")
        if self.ball_size > self.field_width or self.ball_size > self.field_height:
            raise ValueError("ball_size must fit within the field")

    def _validate_input(self, value: float, name: str) -> float:
        if not self._INPUT_MIN <= value <= self._INPUT_MAX:
            raise ValueError(f"{name} must be between -1.0 and 1.0")
        return value

    def _clamp_paddle(self, paddle_y: float) -> float:
        return max(0.0, min(paddle_y, self.field_height - self.paddle_height))

    def _handle_wall_collisions(self) -> None:
        if self.ball_y <= 0.0:
            self.ball_y = 0.0
            self.ball_velocity_y = abs(self.ball_velocity_y)
        elif self.ball_y + self.ball_size >= self.field_height:
            self.ball_y = self.field_height - self.ball_size
            self.ball_velocity_y = -abs(self.ball_velocity_y)

    def _handle_paddle_collisions(self) -> None:
        left_paddle_x = self.paddle_offset
        right_paddle_x = self.field_width - self.paddle_offset - self.paddle_width

        if self.ball_velocity_x < 0 and self._intersects_paddle(left_paddle_x, self.player1_paddle_y):
            self.ball_x = left_paddle_x + self.paddle_width
            self._bounce_from_paddle(direction=1.0, paddle_y=self.player1_paddle_y)
        elif self.ball_velocity_x > 0 and self._intersects_paddle(right_paddle_x, self.player2_paddle_y):
            self.ball_x = right_paddle_x - self.ball_size
            self._bounce_from_paddle(direction=-1.0, paddle_y=self.player2_paddle_y)

    def _intersects_paddle(self, paddle_x: float, paddle_y: float) -> bool:
        ball_left = self.ball_x
        ball_right = self.ball_x + self.ball_size
        ball_top = self.ball_y
        ball_bottom = self.ball_y + self.ball_size

        paddle_left = paddle_x
        paddle_right = paddle_x + self.paddle_width
        paddle_top = paddle_y
        paddle_bottom = paddle_y + self.paddle_height

        horizontal_overlap = ball_left < paddle_right and ball_right > paddle_left
        vertical_overlap = ball_top < paddle_bottom and ball_bottom > paddle_top
        return horizontal_overlap and vertical_overlap

    def _bounce_from_paddle(self, direction: float, paddle_y: float) -> None:
        paddle_center_y = paddle_y + (self.paddle_height / 2.0)
        ball_center_y = self.ball_y + (self.ball_size / 2.0)
        relative_intersection = (ball_center_y - paddle_center_y) / (self.paddle_height / 2.0)
        clamped_intersection = max(-1.0, min(1.0, relative_intersection))

        speed_x = abs(self.ball_velocity_x)
        speed_y = max(abs(self.ball_velocity_y), self.initial_ball_speed_y)

        self.ball_velocity_x = direction * speed_x
        self.ball_velocity_y = clamped_intersection * max(speed_y, speed_x * self.max_bounce_angle)

    def _handle_scoring(self) -> int:
        if self._is_ball_past_left_boundary():
            self.player2_score += 1
            self._reset_ball(direction=-1.0)
            return 2
        if self._is_ball_past_right_boundary():
            self.player1_score += 1
            self._reset_ball(direction=1.0)
            return 1
        return 0

    def _is_ball_past_left_boundary(self) -> bool:
        return self.ball_x + self.ball_size < 0.0

    def _is_ball_past_right_boundary(self) -> bool:
        return self.ball_x > self.field_width

    def _reset_ball(self, direction: float) -> None:
        self.ball_x = (self.field_width - self.ball_size) / 2.0
        self.ball_y = (self.field_height - self.ball_size) / 2.0
        self.ball_velocity_x = abs(self.initial_ball_speed_x) * direction
        self.ball_velocity_y = self.initial_ball_speed_y
