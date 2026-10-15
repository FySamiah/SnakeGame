"""Le chef d'orchestre : boucle principale et gestion des états."""

import pygame

from . import ui
from .food import spawn_food
from .settings import (
    COLOR_BACKGROUND, COLOR_FOOD, COLOR_SNAKE_HEAD, COLOR_TEXT,
    COLOR_TEXT_SECONDARY, COLS, DEFAULT_DIFFICULTY, DIFFICULTIES, FPS, ROWS,
    SNAKE_START_LENGTH, WINDOW_HEIGHT, WINDOW_WIDTH,
)
from .snake import DOWN, LEFT, RIGHT, UP, Snake, is_wall
from .storage import load_highscores, save_highscores

# --- États du jeu ---
STATE_MENU = "menu"
STATE_PLAYING = "playing"
STATE_PAUSED = "paused"
STATE_GAME_OVER = "game_over"
STATE_WON = "won"
START_STATES = (STATE_MENU, STATE_GAME_OVER, STATE_WON)  # Entrée lance une partie

# Touche du clavier -> direction (flèches, ZQSD et WASD)
KEY_TO_DIRECTION = {
    pygame.K_UP: UP,
    pygame.K_z: UP,
    pygame.K_w: UP,
    pygame.K_DOWN: DOWN,
    pygame.K_s: DOWN,
    pygame.K_LEFT: LEFT,
    pygame.K_q: LEFT,
    pygame.K_a: LEFT,
    pygame.K_RIGHT: RIGHT,
    pygame.K_d: RIGHT,
}


class Game:
    """Détient la fenêtre, l'état du jeu et la boucle principale."""

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Snake Minimal")
        self.clock = pygame.time.Clock()
        self.fonts = ui.load_fonts()
        self.overlay = ui.make_overlay()

        self.highscores = load_highscores()
        self.difficulty_index = DEFAULT_DIFFICULTY  # choix affiché dans le menu
        self.running = True
        self._new_round()
        self.state = STATE_MENU

    # ------------------------------------------------------------ Partie

    def _new_round(self):
        """Prépare une nouvelle partie avec la difficulté choisie dans le menu."""
        self.difficulty = DIFFICULTIES[self.difficulty_index]  # figée pour la partie
        self.move_interval = self.difficulty["interval"]       # délai actuel, en ms
        self.move_timer = 0                                    # temps accumulé, en ms
        self.score = 0
        self.snake = Snake(COLS // 2, ROWS // 2, SNAKE_START_LENGTH)
        self.food = spawn_food(set(self.snake.body))

    @property
    def best(self):
        """Record de la difficulté de la partie en cours."""
        return self.highscores[self.difficulty["key"]]

    # ------------------------------------------------------- Boucle principale

    def run(self):
        while self.running:
            # Temps écoulé depuis le tour précédent (plafonné pour éviter
            # un grand saut si la fenêtre est gelée un instant)
            dt = min(self.clock.tick(FPS), self.move_interval)

            self._handle_events()
            self._update(dt)
            self._draw()
        pygame.quit()

    # ---------------------------------------------------------- Événements

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                self._on_key(event.key)

    def _on_key(self, key):
        """L'effet d'une touche dépend de l'état."""
        if key == pygame.K_ESCAPE:
            if self.state == STATE_MENU:
                self.running = False
            else:
                self.state = STATE_MENU
        elif key == pygame.K_RETURN and self.state in START_STATES:
            self._new_round()
            self.state = STATE_PLAYING
        elif key == pygame.K_p and self.state in (STATE_PLAYING, STATE_PAUSED):
            self.state = STATE_PAUSED if self.state == STATE_PLAYING else STATE_PLAYING
        elif key in KEY_TO_DIRECTION:
            direction = KEY_TO_DIRECTION[key]
            if self.state == STATE_MENU:
                self._change_difficulty(direction)
            elif self.state == STATE_PLAYING:
                self.snake.turn(direction)

    def _change_difficulty(self, direction):
        """Dans le menu, gauche et droite changent la difficulté (en boucle)."""
        if direction == LEFT:
            self.difficulty_index = (self.difficulty_index - 1) % len(DIFFICULTIES)
        elif direction == RIGHT:
            self.difficulty_index = (self.difficulty_index + 1) % len(DIFFICULTIES)

    # ---------------------------------------------------------- Mise à jour

    def _update(self, dt):
        """Fait avancer le serpent à intervalle régulier, pendant une partie."""
        if self.state != STATE_PLAYING:
            return

        self.move_timer += dt
        while self.move_timer >= self.move_interval:
            self.move_timer -= self.move_interval

            new_head = self.snake.next_head()
            grow = new_head == self.food  # va-t-il manger ?

            # Collisions : on teste AVANT de bouger
            if is_wall(new_head) or self.snake.hits_body(new_head, grow):
                self.state = STATE_GAME_OVER
                return

            self.snake.step(grow)

            if grow:
                self._on_food_eaten()
                if self.food is None:  # plus aucune case libre : victoire
                    self.state = STATE_WON
                    return

    def _on_food_eaten(self):
        """Score, accélération, record et nouvelle nourriture."""
        self.score += 1

        # Le serpent accélère, sans descendre sous le plancher
        self.move_interval = max(
            self.difficulty["min_interval"],
            self.move_interval - self.difficulty["speedup"],
        )

        # Nouveau record : on le mémorise et on le sauvegarde
        if self.score > self.best:
            self.highscores[self.difficulty["key"]] = self.score
            save_highscores(self.highscores)

        self.food = spawn_food(set(self.snake.body))

    # ---------------------------------------------------------------- Dessin

    def _draw(self):
        self.screen.fill(COLOR_BACKGROUND)

        if self.state == STATE_MENU:
            choice = DIFFICULTIES[self.difficulty_index]
            ui.draw_menu(self.screen, choice, self.highscores[choice["key"]], self.fonts)
        else:
            self._draw_round()

        pygame.display.flip()

    def _draw_round(self):
        """Dessine la partie, puis la couche de pause ou de fin si besoin."""
        ui.draw_header(self.screen, self.score, self.best, self.difficulty["label"], self.fonts)
        ui.draw_board(self.screen)
        if self.food is not None:
            ui.draw_food(self.screen, self.food)
        ui.draw_snake(self.screen, self.snake)

        if self.state == STATE_PLAYING:
            ui.draw_footer(self.screen, self.fonts)
        elif self.state == STATE_PAUSED:
            ui.draw_panel(self.screen, self.overlay, "PAUSE", COLOR_TEXT, [
                ("P : reprendre", COLOR_TEXT_SECONDARY, "small"),
                ("Échap : menu", COLOR_TEXT_SECONDARY, "small"),
            ], self.fonts)
        else:  # défaite ou victoire
            if self.state == STATE_WON:
                title, title_color = "VICTOIRE", COLOR_SNAKE_HEAD
            else:
                title, title_color = "GAME OVER", COLOR_FOOD
            ui.draw_panel(self.screen, self.overlay, title, title_color, [
                (f"Score  {self.score}", COLOR_TEXT, "medium"),
                (f"Record  {self.best}", COLOR_TEXT_SECONDARY, "medium"),
                ("Entrée : rejouer", COLOR_TEXT_SECONDARY, "small"),
                ("Échap : menu", COLOR_TEXT_SECONDARY, "small"),
            ], self.fonts)