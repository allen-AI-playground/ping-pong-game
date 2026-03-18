"""Tests for shared.game_state.GameState."""

from __future__ import annotations

import json
import unittest

from shared.game_state import GameState
from shared.constants import (
    BALL_SPEED,
    PADDLE_HEIGHT,
    PADDLE_SPEED,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    WINNING_SCORE,
)


class TestGameStateInit(unittest.TestCase):
    """Verify initial state values."""

    def test_initial_scores(self):
        state = GameState()
        self.assertEqual(state.score1, 0)
        self.assertEqual(state.score2, 0)

    def test_initial_ball_position(self):
        state = GameState()
        self.assertEqual(state.ball_x, SCREEN_WIDTH / 2)
        self.assertEqual(state.ball_y, SCREEN_HEIGHT / 2)

    def test_initial_paddle_positions(self):
        state = GameState()
        expected_y = (SCREEN_HEIGHT - PADDLE_HEIGHT) / 2
        self.assertEqual(state.paddle1_y, expected_y)
        self.assertEqual(state.paddle2_y, expected_y)

    def test_game_not_over(self):
        state = GameState()
        self.assertFalse(state.game_over)
        self.assertEqual(state.winner, 0)


class TestPaddleMovement(unittest.TestCase):
    """Verify paddle movement and clamping."""

    def test_paddle1_moves_up(self):
        state = GameState()
        initial_y = state.paddle1_y
        state.update({"up": True}, {})
        self.assertAlmostEqual(state.paddle1_y, initial_y - PADDLE_SPEED)

    def test_paddle1_moves_down(self):
        state = GameState()
        initial_y = state.paddle1_y
        state.update({"down": True}, {})
        self.assertAlmostEqual(state.paddle1_y, initial_y + PADDLE_SPEED)

    def test_paddle2_moves_up(self):
        state = GameState()
        initial_y = state.paddle2_y
        state.update({}, {"up": True})
        self.assertAlmostEqual(state.paddle2_y, initial_y - PADDLE_SPEED)

    def test_paddle2_moves_down(self):
        state = GameState()
        initial_y = state.paddle2_y
        state.update({}, {"down": True})
        self.assertAlmostEqual(state.paddle2_y, initial_y + PADDLE_SPEED)

    def test_paddle_clamp_top(self):
        state = GameState()
        state.paddle1_y = 0.0
        state.update({"up": True}, {})
        self.assertEqual(state.paddle1_y, 0.0)

    def test_paddle_clamp_bottom(self):
        state = GameState()
        state.paddle1_y = SCREEN_HEIGHT - PADDLE_HEIGHT
        state.update({"down": True}, {})
        self.assertEqual(state.paddle1_y, SCREEN_HEIGHT - PADDLE_HEIGHT)

    def test_both_up_and_down_cancel(self):
        """Pressing up + down simultaneously should not move the paddle."""
        state = GameState()
        initial_y = state.paddle1_y
        state.update({"up": True, "down": True}, {})
        self.assertEqual(state.paddle1_y, initial_y)

    def test_no_input_no_movement(self):
        state = GameState()
        initial_y = state.paddle1_y
        state.update({}, {})
        self.assertEqual(state.paddle1_y, initial_y)


class TestBallPhysics(unittest.TestCase):
    """Verify ball movement, wall bouncing, and paddle collisions."""

    def test_ball_moves(self):
        state = GameState()
        bx, by = state.ball_x, state.ball_y
        state.update({}, {})
        self.assertNotEqual(state.ball_x, bx)
        self.assertNotEqual(state.ball_y, by)

    def test_ball_bounces_off_top_wall(self):
        state = GameState()
        state.ball_y = 0.5
        state.ball_dy = -BALL_SPEED
        state.ball_dx = 0  # isolate vertical movement
        state.update({}, {})
        self.assertGreater(state.ball_dy, 0, "Ball should bounce downward")

    def test_ball_bounces_off_bottom_wall(self):
        state = GameState()
        state.ball_y = SCREEN_HEIGHT - 0.5
        state.ball_dy = BALL_SPEED
        state.ball_dx = 0
        state.update({}, {})
        self.assertLess(state.ball_dy, 0, "Ball should bounce upward")

    def test_ball_bounces_off_paddle1(self):
        state = GameState()
        # Place ball just inside paddle 1 zone, moving left
        state.ball_x = state.paddle_width + 0.5
        state.ball_y = state.paddle1_y + state.paddle_height / 2
        state.ball_dx = -BALL_SPEED
        state.ball_dy = 0
        state.update({}, {})
        self.assertGreater(state.ball_dx, 0, "Ball should bounce right")

    def test_ball_bounces_off_paddle2(self):
        state = GameState()
        # Place ball just inside paddle 2 zone, moving right
        state.ball_x = SCREEN_WIDTH - state.paddle_width - 0.5
        state.ball_y = state.paddle2_y + state.paddle_height / 2
        state.ball_dx = BALL_SPEED
        state.ball_dy = 0
        state.update({}, {})
        self.assertLess(state.ball_dx, 0, "Ball should bounce left")


class TestScoring(unittest.TestCase):
    """Verify scoring and game-over logic."""

    def test_player2_scores_when_ball_exits_left(self):
        state = GameState()
        state.ball_x = 0.5
        state.ball_dx = -BALL_SPEED
        state.ball_dy = 0
        # Move paddle out of the way
        state.paddle1_y = SCREEN_HEIGHT
        state.update({}, {})
        self.assertEqual(state.score2, 1)

    def test_player1_scores_when_ball_exits_right(self):
        state = GameState()
        state.ball_x = SCREEN_WIDTH - 0.5
        state.ball_dx = BALL_SPEED
        state.ball_dy = 0
        state.paddle2_y = SCREEN_HEIGHT
        state.update({}, {})
        self.assertEqual(state.score1, 1)

    def test_ball_resets_after_scoring(self):
        state = GameState()
        state.ball_x = 0.5
        state.ball_dx = -BALL_SPEED
        state.ball_dy = 0
        state.paddle1_y = SCREEN_HEIGHT
        state.update({}, {})
        self.assertEqual(state.ball_x, SCREEN_WIDTH / 2)
        self.assertEqual(state.ball_y, SCREEN_HEIGHT / 2)

    def test_game_over_player1_wins(self):
        state = GameState()
        state.score1 = WINNING_SCORE - 1
        state.ball_x = SCREEN_WIDTH - 0.5
        state.ball_dx = BALL_SPEED
        state.ball_dy = 0
        state.paddle2_y = SCREEN_HEIGHT
        state.update({}, {})
        self.assertTrue(state.game_over)
        self.assertEqual(state.winner, 1)

    def test_game_over_player2_wins(self):
        state = GameState()
        state.score2 = WINNING_SCORE - 1
        state.ball_x = 0.5
        state.ball_dx = -BALL_SPEED
        state.ball_dy = 0
        state.paddle1_y = SCREEN_HEIGHT
        state.update({}, {})
        self.assertTrue(state.game_over)
        self.assertEqual(state.winner, 2)

    def test_no_update_after_game_over(self):
        state = GameState()
        state.game_over = True
        state.winner = 1
        old_ball_x = state.ball_x
        state.update({"up": True}, {"down": True})
        self.assertEqual(state.ball_x, old_ball_x, "State should not change after game over")


class TestSerialization(unittest.TestCase):
    """Verify serialize / deserialize round-trip."""

    def test_serialize_returns_valid_json(self):
        state = GameState()
        data = json.loads(state.serialize())
        self.assertIn("paddle1_y", data)
        self.assertIn("paddle2_y", data)
        self.assertIn("ball_x", data)
        self.assertIn("ball_y", data)
        self.assertIn("score1", data)
        self.assertIn("score2", data)
        self.assertIn("game_over", data)
        self.assertIn("winner", data)

    def test_deserialize_round_trip(self):
        state = GameState()
        serialized = state.serialize()
        data = GameState.deserialize(serialized)
        self.assertEqual(data["score1"], 0)
        self.assertEqual(data["score2"], 0)

    def test_serialize_reflects_state_changes(self):
        state = GameState()
        state.score1 = 5
        state.score2 = 3
        data = json.loads(state.serialize())
        self.assertEqual(data["score1"], 5)
        self.assertEqual(data["score2"], 3)


class TestReset(unittest.TestCase):
    """Verify full game reset."""

    def test_reset_clears_scores(self):
        state = GameState()
        state.score1 = 10
        state.score2 = 7
        state.game_over = True
        state.winner = 1
        state.reset()
        self.assertEqual(state.score1, 0)
        self.assertEqual(state.score2, 0)
        self.assertFalse(state.game_over)
        self.assertEqual(state.winner, 0)

    def test_reset_centers_ball(self):
        state = GameState()
        state.ball_x = 10
        state.ball_y = 10
        state.reset()
        self.assertEqual(state.ball_x, SCREEN_WIDTH / 2)
        self.assertEqual(state.ball_y, SCREEN_HEIGHT / 2)


if __name__ == "__main__":
    unittest.main()
