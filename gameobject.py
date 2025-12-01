import tkinter as tk
import random
import time


class GameObject(object):
    def __init__(self, canvas, item):
        self.canvas = canvas
        self.item = item

    def get_position(self):
        return self.canvas.coords(self.item)

    def move(self, x, y):
        self.canvas.move(self.item, x, y)

    def delete(self):
        self.canvas.delete(self.item)


class Ball(GameObject):
    def __init__(self, canvas, x, y, is_fire=False):
        self.radius = 10
        self.direction = [1, -1]
        self.speed = 5
        self.is_fire = is_fire
        fill_color = 'orange' if is_fire else 'white'
        item = canvas.create_oval(x - self.radius, y - self.radius,
                                  x + self.radius, y + self.radius,
                                  fill=fill_color)
        super(Ball, self).__init__(canvas, item)

    def update(self):
        coords = self.get_position()
        width = self.canvas.winfo_width()
        if coords[0] <= 0 or coords[2] >= width:
            self.direction[0] *= -1
        if coords[1] <= 0:
            self.direction[1] *= -1
        x = self.direction[0] * self.speed
        y = self.direction[1] * self.speed
        self.move(x, y)

    def collide(self, game_objects):
        coords = self.get_position()
        x = (coords[0] + coords[2]) * 0.5
        if len(game_objects) > 1:
            self.direction[1] *= -1
        elif len(game_objects) == 1:
            game_object = game_objects[0]
            obj_coords = game_object.get_position()
            if x > obj_coords[2]:
                self.direction[0] = 1
            elif x < obj_coords[0]:
                self.direction[0] = -1
            else:
                self.direction[1] *= -1

        for game_object in game_objects:
            if isinstance(game_object, Brick):
                if self.is_fire:
                    # Fire ball: destroy in one go by applying all hits
                    for _ in range(game_object.hits):
                        game_object.hit()
                else:
                    game_object.hit()


class Paddle(GameObject):
    def __init__(self, canvas, x, y):
        self.width = 80
        self.height = 10
        self.ball = None
        item = canvas.create_rectangle(x - self.width / 2,
                                       y - self.height / 2,
                                       x + self.width / 2,
                                       y + self.height / 2,
                                       fill='#FFB643')
        super(Paddle, self).__init__(canvas, item)

    def set_ball(self, ball):
        self.ball = ball

    def move(self, offset):
        coords = self.get_position()
        width = self.canvas.winfo_width()
        if coords[0] + offset >= 0 and coords[2] + offset <= width:
            super(Paddle, self).move(offset, 0)
            if self.ball is not None:
                self.ball.move(offset, 0)


class Brick(GameObject):
    COLORS = {1: '#4535AA', 2: '#ED639E', 3: '#8FE1A2'}
    POINTS = {3: 1, 2: 2, 1: 3}

    def __init__(self, canvas, x, y, hits):
        self.width = 75
        self.height = 20
        self.hits = hits
        self.initial_hits = hits
        color = Brick.COLORS[hits]
        item = canvas.create_rectangle(x - self.width / 2,
                                       y - self.height / 2,
                                       x + self.width / 2,
                                       y + self.height / 2,
                                       fill=color, tags='brick')
        super(Brick, self).__init__(canvas, item)
    def hit(self):
        if self.hits <= 0:
            return
        self.hits -= 1
        if self.hits == 0:
            self.delete()
        else:
            self.canvas.itemconfig(self.item, fill=Brick.COLORS[self.hits])

    def get_score(self):
        return Brick.POINTS[self.initial_hits]


class PowerUp(GameObject):
    def __init__(self, canvas, x, y, power_type):
        self.power_type = power_type
        self.width = 15
        self.height = 15
        color = 'red' if power_type == 'fire' else 'yellow'
        item = canvas.create_oval(x - self.width/2, y - self.height/2,
                                  x + self.width/2, y + self.height/2,
                                  fill=color, outline='black')
        super(PowerUp, self).__init__(canvas, item)

    def update(self):
        self.move(0, 3)


class Game(tk.Frame):
    def __init__(self, master):
        super(Game, self).__init__(master)
        self.lives = 3
        self.score = 0
        self.width = 610
        self.height = 400
        self.canvas = tk.Canvas(self, bg='#D6D1F5', width=self.width, height=self.height)
        self.canvas.pack()
        self.pack()

        self.items = {}
        self.balls = []
        self.ball = None
        self.paddle = Paddle(self.canvas, self.width/2, 326)
        self.items[self.paddle.item] = self.paddle

        for x in range(5, self.width - 5, 75):
            self.add_brick(x + 37.5, 50, 3)
            self.add_brick(x + 37.5, 70, 2)
            self.add_brick(x + 37.5, 90, 1)

        self.hud = None
        self.score_text = None
        self.timer_text = None
        self.power_ups = []
        self.start_time = None
        self.last_power_minute = 0  # last minute when power spawned

        self.setup_game()
        self.canvas.focus_set()
        self.canvas.bind('<Left>', lambda _: self.paddle.move(-10))
        self.canvas.bind('<Right>', lambda _: self.paddle.move(10))

    def setup_game(self):
        self.add_initial_ball()
        self.update_lives_text()
        self.update_score_text()
        self.text = self.draw_text(300, 200, 'Press Space to start')
        self.canvas.bind('<space>', lambda _: self.start_game())
        self.start_time = time.time()
        self.last_power_minute = 0
        self.update_timer()

    def add_initial_ball(self):
        if self.ball is not None:
            self.ball.delete()
        paddle_coords = self.paddle.get_position()
        x = (paddle_coords[0] + paddle_coords[2]) * 0.5
        self.ball = Ball(self.canvas, x, 310)
        self.balls = [self.ball]
        self.paddle.set_ball(self.ball)

    def add_ball(self, is_fire=False):
        paddle_coords = self.paddle.get_position()
        x = (paddle_coords[0] + paddle_coords[2]) * 0.5
        new_ball = Ball(self.canvas, x, 310, is_fire=is_fire)
        self.balls.append(new_ball)

    def add_brick(self, x, y, hits):
        brick = Brick(self.canvas, x, y, hits)
        self.items[brick.item] = brick

    def draw_text(self, x, y, text, size='40'):
        font = ('Forte', size)
        return self.canvas.create_text(x, y, text=text, font=font)

    def update_lives_text(self):
        text = f'Lives: {self.lives}'
        if self.hud is None:
            self.hud = self.draw_text(50, 20, text, 15)
        else:
            self.canvas.itemconfig(self.hud, text=text)

    def update_score_text(self):
        text = f'Score: {self.score}'
        if self.score_text is None:
            self.score_text = self.draw_text(self.width - 70, 20, text, 15)
        else:
            self.canvas.itemconfig(self.score_text, text=text)

    def update_timer(self):
        if self.start_time is None:
            elapsed = 0
        else:
            elapsed = int(time.time() - self.start_time)
        # Update timer display
        timer_str = f'Time: {elapsed}s'
        if self.timer_text is None:
            self.timer_text = self.draw_text(self.width - 70, 45, timer_str, 12)
        else:
            self.canvas.itemconfig(self.timer_text, text=timer_str)

        # Spawn power-up every full minute (60s, 120s, ...)
        current_minute = elapsed // 10
        if elapsed >= 10 and current_minute > self.last_power_minute and self.ball is not None:
            self.spawn_power_up()
            self.last_power_minute = current_minute

        # Continue updating every second
        self.after(1000, self.update_timer)

    def spawn_power_up(self):
        x = random.randint(20, self.width - 20)
        power_type = random.choice(['fire', 'triple'])
        power = PowerUp(self.canvas, x, 0, power_type)
        self.power_ups.append(power)
        self.items[power.item] = power

    def start_game(self):
        self.canvas.unbind('<space>')
        self.canvas.delete(self.text)
        self.paddle.ball = None
        self.game_loop()

    def game_loop(self):
        # Update all balls
        balls_alive = [] 
        for ball in self.balls:
            if ball.speed is not None:
                ball.update()
                # ⚠️ PERIKSA: apakah bola jatuh ke bawah?
                if ball.get_position()[3] >= self.height:
                    ball.speed = None  # hentikan bola
                else:
                    balls_alive.append(ball)
            # Jika speed None, abaikan (bola mati)
        self.balls = balls_alive

        # Update power-ups
        active_powers = []
        for power in self.power_ups:
            power.update()
            if power.get_position()[3] < self.height:
                active_powers.append(power)
            else:
                power.delete()
                if power.item in self.items:
                    del self.items[power.item]
        self.power_ups = active_powers

        # Collision handling
        self.check_collisions()
        self.check_power_collisions()

        num_bricks = len(self.canvas.find_withtag('brick'))
        has_live_ball = len(self.balls) > 0  # hanya bola yang belum jatuh

        if num_bricks == 0:
            for ball in self.balls:
                ball.speed = None
            self.draw_text(300, 200, 'You win! You the Breaker of Bricks.')
        elif not has_live_ball:
            self.lives -= 1
            if self.lives < 0:
                self.draw_text(300, 200, 'You Lose! Game Over!')
            else:
                self.after(1000, self.setup_game)
        else:
            self.after(50, self.game_loop)
            
    def check_collisions(self):
        brick_items_before = {item for item, obj in self.items.items() if isinstance(obj, Brick)}
        
        for ball in self.balls[:]:
            coords = ball.get_position()
            overlapping = self.canvas.find_overlapping(*coords)
            objects = [self.items[i] for i in overlapping if i in self.items]
            ball.collide(objects)

        brick_items_after = set()
        for item, obj in self.items.items():
            if isinstance(obj, Brick):
                if self.canvas.find_withtag(obj.item):
                    brick_items_after.add(item)

        destroyed = brick_items_before - brick_items_after
        for item in destroyed:
            brick = self.items[item]
            self.score += brick.get_score()
            self.update_score_text()
            del self.items[item]

    def check_power_collisions(self):
        paddle_coords = self.paddle.get_position()
        p_x1, p_y1, p_x2, p_y2 = paddle_coords
        for power in self.power_ups[:]:
            pu_coords = power.get_position()
            pu_x1, pu_y1, pu_x2, pu_y2 = pu_coords
            # Simple overlap check
            if (p_x1 < pu_x2 and p_x2 > pu_x1 and p_y1 < pu_y2 and p_y2 > pu_y1):
                # Collected!
                if power.power_type == 'fire':
                    # Replace main ball with fire ball
                    self.add_ball(is_fire=True)
                    if self.ball and self.ball in self.balls:
                        self.ball.delete()
                        self.balls.remove(self.ball)
                    self.ball = None
                elif power.power_type == 'triple':
                    for _ in range(2):
                        self.add_ball(is_fire=False)
                # Clean up
                power.delete()
                if power.item in self.items:
                    del self.items[power.item]
                self.power_ups.remove(power)


if __name__ == '__main__':
    root = tk.Tk()
    root.title('Break those Bricks!')
    game = Game(root)
    game.mainloop()
