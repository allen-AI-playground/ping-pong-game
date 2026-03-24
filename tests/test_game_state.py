import unittest

from shared import GameState


class GameStateTests(unittest.TestCase):
    def test_initial_state_is_centered(self):
        state = GameState()

        self.assertEqual(state.player1_score, 0)
        self.assertEqual(state.player2_score, 0)
        self.assertAlmostEqual(state.player1_paddle_y, 160.0)
        self.assertAlmostEqual(state.player2_paddle_y, 160.0)
        self.assertAlmostEqual(state.ball_x, 395.0)
        self.assertAlmostEqual(state.ball_y, 195.0)
        self.assertGreater(state.ball_velocity_x, 0.0)

    def test_update_moves_paddles_and_ball(self):
        state = GameState()

        state.update(0.5, -1.0, 1.0)

        self.assertAlmostEqual(state.player1_paddle_y, 10.0)
        self.assertAlmostEqual(state.player2_paddle_y, 310.0)
        self.assertAlmostEqual(state.ball_x, 520.0)
        self.assertAlmostEqual(state.ball_y, 255.0)

    def test_paddles_are_clamped_to_bounds(self):
        state = GameState()

        state.update(10.0, -1.0, 1.0)

        self.assertEqual(state.player1_paddle_y, 0.0)
        self.assertEqual(state.player2_paddle_y, state.field_height - state.paddle_height)

    def test_ball_bounces_off_top_wall(self):
        state = GameState()
        state.ball_y = 1.0
        state.ball_velocity_y = -100.0

        state.update(0.1, 0.0, 0.0)

        self.assertEqual(state.ball_y, 0.0)
        self.assertGreater(state.ball_velocity_y, 0.0)

    def test_ball_bounces_off_bottom_wall(self):
        state = GameState()
        state.ball_y = state.field_height - state.ball_size - 1.0
        state.ball_velocity_y = 100.0

        state.update(0.1, 0.0, 0.0)

        self.assertEqual(state.ball_y, state.field_height - state.ball_size)
        self.assertLess(state.ball_velocity_y, 0.0)

    def test_ball_bounces_off_left_paddle(self):
        state = GameState()
        state.ball_x = state.paddle_offset + state.paddle_width - 1.0
        state.ball_y = state.player1_paddle_y + (state.paddle_height / 2.0) - (state.ball_size / 2.0)
        state.ball_velocity_x = -200.0
        state.ball_velocity_y = 0.0

        state.update(0.01, 0.0, 0.0)

        self.assertGreater(state.ball_velocity_x, 0.0)
        self.assertEqual(state.ball_x, state.paddle_offset + state.paddle_width)

    def test_ball_bounces_off_right_paddle(self):
        state = GameState()
        right_paddle_x = state.field_width - state.paddle_offset - state.paddle_width
        state.ball_x = right_paddle_x - state.ball_size + 1.0
        state.ball_y = state.player2_paddle_y + (state.paddle_height / 2.0) - (state.ball_size / 2.0)
        state.ball_velocity_x = 200.0
        state.ball_velocity_y = 0.0

        state.update(0.01, 0.0, 0.0)

        self.assertLess(state.ball_velocity_x, 0.0)
        self.assertEqual(state.ball_x, right_paddle_x - state.ball_size)

    def test_player1_scores_when_ball_exits_right_side(self):
        state = GameState()
        state.ball_x = state.field_width + 1.0

        scorer = state.update(0.01, 0.0, 0.0)

        self.assertEqual(scorer, 1)
        self.assertEqual(state.player1_score, 1)
        self.assertEqual(state.player2_score, 0)
        self.assertGreater(state.ball_velocity_x, 0.0)

    def test_player2_scores_when_ball_exits_left_side(self):
        state = GameState()
        state.ball_x = -state.ball_size - 1.0

        scorer = state.update(0.01, 0.0, 0.0)

        self.assertEqual(scorer, 2)
        self.assertEqual(state.player1_score, 0)
        self.assertEqual(state.player2_score, 1)
        self.assertLess(state.ball_velocity_x, 0.0)

    def test_zero_delta_time_does_not_change_state(self):
        state = GameState()
        initial = (state.player1_paddle_y, state.player2_paddle_y, state.ball_x, state.ball_y)

        scorer = state.update(0.0, 0.0, 0.0)

        self.assertEqual(scorer, 0)
        self.assertEqual(initial, (state.player1_paddle_y, state.player2_paddle_y, state.ball_x, state.ball_y))

    def test_negative_delta_time_raises(self):
        state = GameState()

        with self.assertRaises(ValueError):
            state.update(-0.1, 0.0, 0.0)

    def test_out_of_range_input_raises(self):
        state = GameState()

        with self.assertRaises(ValueError):
            state.update(0.1, 1.5, 0.0)

    def test_invalid_dimensions_raise(self):
        with self.assertRaises(ValueError):
            GameState(field_height=50.0, paddle_height=80.0)


if __name__ == "__main__":
    unittest.main()
