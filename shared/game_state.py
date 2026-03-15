import math

class GameConfig:
    WIDTH = 800
    HEIGHT = 600
    PADDLE_WIDTH = 20
    PADDLE_HEIGHT = 100
    PADDLE_OFFSET_X = 50
    BALL_SIZE = 10
    PADDLE_SPEED = 400.0
    BALL_INITIAL_SPEED_X = 300.0
    BALL_INITIAL_SPEED_Y = 300.0

class GameState:
    def __init__(self):
        self.reset_game()
        self.score1 = 0
        self.score2 = 0

    def reset_game(self):
        self.paddle1_y = GameConfig.HEIGHT / 2
        self.paddle2_y = GameConfig.HEIGHT / 2
        self.ball_x = GameConfig.WIDTH / 2
        self.ball_y = GameConfig.HEIGHT / 2
        # Start ball moving towards player 1
        self.ball_vx = -GameConfig.BALL_INITIAL_SPEED_X
        self.ball_vy = GameConfig.BALL_INITIAL_SPEED_Y

    def update(self, delta_time: float, player1_input: dict, player2_input: dict):
        """
        Updates the game state.
        :param delta_time: Time elapsed since last update in seconds.
        :param player1_input: dict like {'up': bool, 'down': bool}
        :param player2_input: dict like {'up': bool, 'down': bool}
        """
        self._update_paddles(delta_time, player1_input, player2_input)
        self._update_ball(delta_time)

    def _update_paddles(self, delta_time: float, p1_input: dict, p2_input: dict):
        # Player 1
        if p1_input.get('up'):
            self.paddle1_y -= GameConfig.PADDLE_SPEED * delta_time
        if p1_input.get('down'):
            self.paddle1_y += GameConfig.PADDLE_SPEED * delta_time
            
        # Player 2
        if p2_input.get('up'):
            self.paddle2_y -= GameConfig.PADDLE_SPEED * delta_time
        if p2_input.get('down'):
            self.paddle2_y += GameConfig.PADDLE_SPEED * delta_time

        # Clamp paddles to screen bounds
        half_paddle = GameConfig.PADDLE_HEIGHT / 2
        self.paddle1_y = max(half_paddle, min(GameConfig.HEIGHT - half_paddle, self.paddle1_y))
        self.paddle2_y = max(half_paddle, min(GameConfig.HEIGHT - half_paddle, self.paddle2_y))

    def _update_ball(self, delta_time: float):
        # Move ball
        self.ball_x += self.ball_vx * delta_time
        self.ball_y += self.ball_vy * delta_time

        half_ball = GameConfig.BALL_SIZE / 2

        # Top and bottom wall collisions
        if self.ball_y - half_ball <= 0:
            self.ball_y = half_ball
            self.ball_vy = abs(self.ball_vy)
        elif self.ball_y + half_ball >= GameConfig.HEIGHT:
            self.ball_y = GameConfig.HEIGHT - half_ball
            self.ball_vy = -abs(self.ball_vy)

        # Paddle collisions
        # Paddle 1 (Left)
        p1_left = GameConfig.PADDLE_OFFSET_X - GameConfig.PADDLE_WIDTH / 2
        p1_right = GameConfig.PADDLE_OFFSET_X + GameConfig.PADDLE_WIDTH / 2
        p1_top = self.paddle1_y - GameConfig.PADDLE_HEIGHT / 2
        p1_bottom = self.paddle1_y + GameConfig.PADDLE_HEIGHT / 2

        if (self.ball_x - half_ball <= p1_right and 
            self.ball_x + half_ball >= p1_left and 
            self.ball_y + half_ball >= p1_top and 
            self.ball_y - half_ball <= p1_bottom):
            
            # Resolve collision
            self.ball_x = p1_right + half_ball
            self.ball_vx = abs(self.ball_vx)
            
            # Add some English (spin) based on where it hit the paddle
            relative_intersect_y = (self.paddle1_y - self.ball_y)
            normalized_intersect = relative_intersect_y / (GameConfig.PADDLE_HEIGHT / 2)
            bounce_angle = normalized_intersect * (math.pi / 4) # Max 45 degrees
            
            speed = math.sqrt(self.ball_vx**2 + self.ball_vy**2)
            # Increase speed slightly on hit
            speed = min(speed * 1.05, 1000.0)
            
            self.ball_vx = speed * math.cos(bounce_angle)
            self.ball_vy = -speed * math.sin(bounce_angle)

        # Paddle 2 (Right)
        p2_x = GameConfig.WIDTH - GameConfig.PADDLE_OFFSET_X
        p2_left = p2_x - GameConfig.PADDLE_WIDTH / 2
        p2_right = p2_x + GameConfig.PADDLE_WIDTH / 2
        p2_top = self.paddle2_y - GameConfig.PADDLE_HEIGHT / 2
        p2_bottom = self.paddle2_y + GameConfig.PADDLE_HEIGHT / 2

        if (self.ball_x + half_ball >= p2_left and 
            self.ball_x - half_ball <= p2_right and 
            self.ball_y + half_ball >= p2_top and 
            self.ball_y - half_ball <= p2_bottom):
            
            # Resolve collision
            self.ball_x = p2_left - half_ball
            self.ball_vx = -abs(self.ball_vx)
            
            # Add some English (spin)
            relative_intersect_y = (self.paddle2_y - self.ball_y)
            normalized_intersect = relative_intersect_y / (GameConfig.PADDLE_HEIGHT / 2)
            bounce_angle = normalized_intersect * (math.pi / 4) # Max 45 degrees
            
            speed = math.sqrt(self.ball_vx**2 + self.ball_vy**2)
            # Increase speed slightly on hit
            speed = min(speed * 1.05, 1000.0)
            
            self.ball_vx = -speed * math.cos(bounce_angle)
            self.ball_vy = -speed * math.sin(bounce_angle)

        # Scoring
        if self.ball_x < 0:
            self.score2 += 1
            self.reset_game()
            self.ball_vx = GameConfig.BALL_INITIAL_SPEED_X # Serve to player 2
        elif self.ball_x > GameConfig.WIDTH:
            self.score1 += 1
            self.reset_game()
            self.ball_vx = -GameConfig.BALL_INITIAL_SPEED_X # Serve to player 1

    def get_state(self) -> dict:
        return {
            'paddle1_y': self.paddle1_y,
            'paddle2_y': self.paddle2_y,
            'ball_x': self.ball_x,
            'ball_y': self.ball_y,
            'ball_vx': self.ball_vx,
            'ball_vy': self.ball_vy,
            'score1': self.score1,
            'score2': self.score2
        }
