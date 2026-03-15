import unittest
import math
from shared.game_state import GameState, GameConfig

class TestGameState(unittest.TestCase):
    def setUp(self):
        self.game = GameState()

    def test_initial_state(self):
        state = self.game.get_state()
        self.assertEqual(state['score1'], 0)
        self.assertEqual(state['score2'], 0)
        self.assertEqual(state['paddle1_y'], GameConfig.HEIGHT / 2)
        self.assertEqual(state['paddle2_y'], GameConfig.HEIGHT / 2)
        self.assertEqual(state['ball_x'], GameConfig.WIDTH / 2)
        self.assertEqual(state['ball_y'], GameConfig.HEIGHT / 2)

    def test_paddle_movement(self):
        dt = 0.1
        initial_y = self.game.paddle1_y
        
        # Test moving up
        self.game.update(dt, {'up': True, 'down': False}, {'up': False, 'down': False})
        self.assertEqual(self.game.paddle1_y, initial_y - GameConfig.PADDLE_SPEED * dt)
        
        # Test moving down
        self.game.update(dt, {'up': False, 'down': True}, {'up': False, 'down': False})
        self.assertEqual(self.game.paddle1_y, initial_y) # Back to center

    def test_paddle_bounds(self):
        dt = 10.0 # Large time delta to hit the wall
        
        # Prevent ball from scoring and resetting game
        self.game.ball_vx = 0
        self.game.ball_vy = 0
        
        # Test top bound
        self.game.update(dt, {'up': True, 'down': False}, {'up': False, 'down': False})
        self.assertEqual(self.game.paddle1_y, GameConfig.PADDLE_HEIGHT / 2)
        
        # Test bottom bound
        self.game.update(dt * 2, {'up': False, 'down': True}, {'up': False, 'down': False})
        self.assertEqual(self.game.paddle1_y, GameConfig.HEIGHT - GameConfig.PADDLE_HEIGHT / 2)

    def test_ball_wall_collision(self):
        # Position ball near top wall moving up
        self.game.ball_y = GameConfig.BALL_SIZE / 2 + 1
        self.game.ball_vy = -100
        
        dt = 0.1
        self.game.update(dt, {}, {})
        
        # Ball should have bounced
        self.assertTrue(self.game.ball_vy > 0)
        self.assertTrue(self.game.ball_y >= GameConfig.BALL_SIZE / 2)

    def test_ball_paddle_collision(self):
        # Position ball right in front of player 1 paddle
        p1_right = GameConfig.PADDLE_OFFSET_X + GameConfig.PADDLE_WIDTH / 2
        self.game.ball_x = p1_right + GameConfig.BALL_SIZE / 2 + 1
        self.game.ball_y = self.game.paddle1_y
        self.game.ball_vx = -100 # Moving left
        self.game.ball_vy = 0
        
        dt = 0.1
        self.game.update(dt, {}, {})
        
        # Ball should have bounced right
        self.assertTrue(self.game.ball_vx > 0)

    def test_scoring(self):
        # Move ball past left screen edge
        self.game.ball_x = -10
        self.game.ball_vx = -100
        
        dt = 0.1
        self.game.update(dt, {}, {})
        
        # Player 2 should score
        self.assertEqual(self.game.score2, 1)
        self.assertEqual(self.game.score1, 0)
        
        # Ball should be reset
        self.assertEqual(self.game.ball_x, GameConfig.WIDTH / 2)

if __name__ == '__main__':
    unittest.main()