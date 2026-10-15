import json
import math
import random
from collections import deque
from pathlib import Path

import pygame

# --- Dimensions de la grille ---
COLS = 20            # nombre de colonnes
ROWS = 20            # nombre de lignes
CELL_SIZE = 30       # côté d'une case, en pixels

# --- Mise en page de la fenêtre ---
MARGIN = 50          # espace à gauche et à droite du plateau
HEADER_HEIGHT = 100  # zone au-dessus du plateau (score, record)
FOOTER_HEIGHT = 80   # zone sous le plateau (indications)

BOARD_WIDTH = COLS * CELL_SIZE
BOARD_HEIGHT = ROWS * CELL_SIZE
WINDOW_WIDTH = BOARD_WIDTH + 2 * MARGIN
WINDOW_HEIGHT = HEADER_HEIGHT + BOARD_HEIGHT + FOOTER_HEIGHT

# Position du coin haut-gauche du plateau dans la fenêtre
BOARD_X = MARGIN
BOARD_Y = HEADER_HEIGHT

FPS = 60

# --- Couleurs (RVB) ---
COLOR_BACKGROUND = (15, 17, 26)
COLOR_BOARD = (24, 27, 39)
COLOR_GRID = (32, 36, 50)
COLOR_SNAKE = (94, 189, 130)
COLOR_SNAKE_HEAD = (140, 235, 170)
COLOR_FOOD = (255, 107, 107)
COLOR_TEXT = (232, 230, 224)
COLOR_TEXT_SECONDARY = (120, 126, 145)
COLOR_OVERLAY = (15, 17, 26, 205)  # 4e valeur : opacité (0 à 255)

BOARD_RADIUS = 12    # arrondi des coins du plateau
SEGMENT_PADDING = 2  # espace entre un segment et le bord de sa case
SEGMENT_RADIUS = 8   # arrondi des segments
FOOD_PADDING = 5     # la nourriture est un peu plus petite qu'un segment
FOOD_PULSE = 1.5     # amplitude de la pulsation, en pixels

# --- Serpent ---
SNAKE_START_LENGTH = 3

# --- Difficultés ---
# interval : délai de départ entre deux pas (ms)
# speedup : millisecondes retirées à chaque pomme
# min_interval : délai minimal, pour que le jeu reste jouable
DIFFICULTIES = [
    {"key": "easy", "label": "Facile", "interval": 180, "speedup": 2, "min_interval": 110},
    {"key": "normal", "label": "Normal", "interval": 150, "speedup": 3, "min_interval": 70},
    {"key": "hard", "label": "Difficile", "interval": 110, "speedup": 4, "min_interval": 45},
]
DEFAULT_DIFFICULTY = 1  # index dans la liste : Normal

# --- Sauvegarde ---
HIGHSCORE_FILE = Path(__file__).resolve().parent / "data" / "highscore.json"

# --- États du jeu ---
STATE_MENU = "menu"
STATE_PLAYING = "playing"
STATE_PAUSED = "paused"
STATE_GAME_OVER = "game_over"
STATE_WON = "won"
START_STATES = (STATE_MENU, STATE_GAME_OVER, STATE_WON)  # Entrée lance une partie

# --- Directions : (dx, dy) ---
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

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


# ---------------------------------------------------------------- Logique

def is_wall(cell):
    """Vrai si la case est en dehors du plateau."""
    col, row = cell
    return not (0 <= col < COLS and 0 <= row < ROWS)


class Snake:
    """Logique du serpent. Aucun dessin ici : seulement des positions."""

    def __init__(self, start_col, start_row, length):
        self.direction = RIGHT
        self.pending = deque()   # ordres de direction en attente (2 maximum)
        self.body = deque()      # body[0] = tête, body[-1] = queue
        for i in range(length):
            self.body.append((start_col - i, start_row))

    @property
    def head(self):
        return self.body[0]

    def turn(self, new_direction):
        """Mémorise un ordre de direction, sauf s'il est inutile ou interdit."""
        # On compare au dernier ordre mémorisé, sinon à la direction actuelle
        last = self.pending[-1] if self.pending else self.direction

        if new_direction == last:
            return  # même direction : rien à faire

        opposite = (new_direction[0] + last[0], new_direction[1] + last[1]) == (0, 0)
        if opposite:
            return  # demi-tour interdit

        if len(self.pending) < 2:
            self.pending.append(new_direction)

    def _head_after(self, direction):
        """Case où serait la tête après un pas dans cette direction.
        Peut être hors du plateau : c'est is_wall() qui le détecte."""
        head_col, head_row = self.body[0]
        dx, dy = direction
        return (head_col + dx, head_row + dy)

    def next_head(self):
        """Prédit la prochaine case de la tête, sans bouger le serpent."""
        direction = self.pending[0] if self.pending else self.direction
        return self._head_after(direction)

    def hits_body(self, cell, grow):
        """Vrai si la case est occupée par le corps.
        Si le serpent ne grandit pas, sa queue va partir : on l'ignore."""
        if grow:
            return cell in self.body
        return cell in list(self.body)[:-1]  # tout sauf la queue

    def step(self, grow=False):
        """Fait avancer le serpent d'une case. Si grow est vrai, il grandit."""
        if self.pending:
            self.direction = self.pending.popleft()

        self.body.appendleft(self._head_after(self.direction))  # nouvelle tête
        if not grow:
            self.body.pop()  # on retire la queue, sauf si le serpent grandit


def spawn_food(occupied):
    """Choisit une case libre au hasard. Renvoie None si le plateau est plein."""
    free_cells = [
        (col, row)
        for col in range(COLS)
        for row in range(ROWS)
        if (col, row) not in occupied
    ]
    if not free_cells:
        return None
    return random.choice(free_cells)


def new_game():
    """Crée un serpent et une nourriture pour une nouvelle partie."""
    snake = Snake(COLS // 2, ROWS // 2, SNAKE_START_LENGTH)
    food = spawn_food(set(snake.body))
    return snake, food


# ------------------------------------------------------------- Sauvegarde

def load_highscores():
    """Lit les records dans le fichier JSON. Renvoie toujours un dictionnaire
    complet : un fichier absent ou invalide donne simplement des records à 0."""
    scores = {difficulty["key"]: 0 for difficulty in DIFFICULTIES}
    try:
        with open(HIGHSCORE_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, ValueError):  # fichier absent, illisible ou JSON invalide
        return scores

    if isinstance(data, dict):
        for key in scores:
            value = data.get(key)
            if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                scores[key] = value
    return scores


def save_highscores(scores):
    """Écrit les records dans le fichier JSON, de façon sûre."""
    try:
        HIGHSCORE_FILE.parent.mkdir(exist_ok=True)
        temp_file = HIGHSCORE_FILE.with_suffix(".tmp")
        with open(temp_file, "w", encoding="utf-8") as file:
            json.dump(scores, file, indent=2)
        temp_file.replace(HIGHSCORE_FILE)  # remplace l'ancien fichier d'un coup
    except OSError as error:
        print(f"Impossible de sauvegarder le record : {error}")


# ---------------------------------------------------------------- Dessin

def draw_centered(screen, font, text, color, y):
    """Écrit un texte centré horizontalement dans la fenêtre. Renvoie sa hauteur."""
    surface = font.render(text, True, color)
    screen.blit(surface, (WINDOW_WIDTH // 2 - surface.get_width() // 2, y))
    return surface.get_height()


def make_overlay():
    """Crée la surface semi-transparente qui assombrit le plateau."""
    overlay = pygame.Surface((BOARD_WIDTH, BOARD_HEIGHT), pygame.SRCALPHA)
    pygame.draw.rect(overlay, COLOR_OVERLAY, overlay.get_rect(), border_radius=BOARD_RADIUS)
    return overlay


def draw_board(screen):
    """Dessine le plateau et sa grille."""
    board_rect = pygame.Rect(BOARD_X, BOARD_Y, BOARD_WIDTH, BOARD_HEIGHT)
    pygame.draw.rect(screen, COLOR_BOARD, board_rect, border_radius=BOARD_RADIUS)

    # Lignes verticales (on saute les bords : col va de 1 à COLS - 1)
    for col in range(1, COLS):
        x = BOARD_X + col * CELL_SIZE
        pygame.draw.line(screen, COLOR_GRID, (x, BOARD_Y), (x, BOARD_Y + BOARD_HEIGHT))

    # Lignes horizontales
    for row in range(1, ROWS):
        y = BOARD_Y + row * CELL_SIZE
        pygame.draw.line(screen, COLOR_GRID, (BOARD_X, y), (BOARD_X + BOARD_WIDTH, y))


def draw_snake(screen, snake):
    """Dessine chaque segment du serpent ; la tête a une couleur plus claire."""
    for index, (col, row) in enumerate(snake.body):
        rect = pygame.Rect(
            BOARD_X + col * CELL_SIZE + SEGMENT_PADDING,
            BOARD_Y + row * CELL_SIZE + SEGMENT_PADDING,
            CELL_SIZE - 2 * SEGMENT_PADDING,
            CELL_SIZE - 2 * SEGMENT_PADDING,
        )
        color = COLOR_SNAKE_HEAD if index == 0 else COLOR_SNAKE
        pygame.draw.rect(screen, color, rect, border_radius=SEGMENT_RADIUS)


def draw_food(screen, food):
    """Dessine la nourriture : un disque corail qui pulse doucement."""
    col, row = food
    center = (
        BOARD_X + col * CELL_SIZE + CELL_SIZE // 2,
        BOARD_Y + row * CELL_SIZE + CELL_SIZE // 2,
    )
    pulse = math.sin(pygame.time.get_ticks() / 300) * FOOD_PULSE
    radius = round(CELL_SIZE // 2 - FOOD_PADDING + pulse)
    pygame.draw.circle(screen, COLOR_FOOD, center, radius)


def draw_header(screen, score, best, difficulty_label, fonts):
    """Score à gauche, difficulté au centre, record à droite."""
    right_edge = BOARD_X + BOARD_WIDTH

    label = fonts["small"].render("SCORE", True, COLOR_TEXT_SECONDARY)
    screen.blit(label, (BOARD_X, 28))
    value = fonts["big"].render(str(score), True, COLOR_TEXT)
    screen.blit(value, (BOARD_X, 46))

    draw_centered(screen, fonts["small"], difficulty_label.upper(), COLOR_TEXT_SECONDARY, 28)

    label = fonts["small"].render("RECORD", True, COLOR_TEXT_SECONDARY)
    screen.blit(label, (right_edge - label.get_width(), 28))
    value = fonts["big"].render(str(best), True, COLOR_TEXT_SECONDARY)
    screen.blit(value, (right_edge - value.get_width(), 46))


def draw_footer(screen, fonts):
    """Indications de commandes sous le plateau."""
    text = "Flèches / ZQSD / WASD : bouger     P : pause     Échap : menu"
    y = BOARD_Y + BOARD_HEIGHT + 30
    draw_centered(screen, fonts["small"], text, COLOR_TEXT_SECONDARY, y)


def draw_menu(screen, difficulty, best, fonts):
    """Écran d'accueil, avec le choix de la difficulté."""
    draw_centered(screen, fonts["title"], "SNAKE MINIMAL", COLOR_TEXT, 200)

    draw_centered(screen, fonts["small"], "DIFFICULTÉ", COLOR_TEXT_SECONDARY, 330)
    draw_centered(screen, fonts["medium"], f"<   {difficulty['label']}   >", COLOR_TEXT, 355)
    if best > 0:
        draw_centered(screen, fonts["small"], f"Record : {best}", COLOR_TEXT_SECONDARY, 405)
    draw_centered(screen, fonts["small"], "Gauche / Droite : changer",
                  COLOR_TEXT_SECONDARY, 435)

    draw_centered(screen, fonts["medium"], "Entrée : jouer", COLOR_SNAKE_HEAD, 500)
    draw_centered(screen, fonts["small"], "Flèches, ZQSD ou WASD pour diriger",
                  COLOR_TEXT_SECONDARY, 560)
    draw_centered(screen, fonts["small"], "Échap : quitter",
                  COLOR_TEXT_SECONDARY, WINDOW_HEIGHT - 60)


def draw_panel(screen, overlay, title, title_color, lines, fonts):
    """Assombrit le plateau puis écrit un titre et des lignes au centre.
    lines est une liste de (texte, couleur, nom_de_police)."""
    screen.blit(overlay, (BOARD_X, BOARD_Y))

    y = BOARD_Y + 170
    y += draw_centered(screen, fonts["title"], title, title_color, y) + 24
    for text, color, font_name in lines:
        y += draw_centered(screen, fonts[font_name], text, color, y) + 10


# ------------------------------------------------------------ Programme

def main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Snake Minimal")
    clock = pygame.time.Clock()

    fonts = {
        "small": pygame.font.SysFont("segoeui", 18),
        "medium": pygame.font.SysFont("segoeui", 28),
        "big": pygame.font.SysFont("segoeui", 40),
        "title": pygame.font.SysFont("segoeui", 56),
    }
    overlay = make_overlay()

    highscores = load_highscores()
    difficulty_index = DEFAULT_DIFFICULTY            # choix affiché dans le menu
    difficulty = DIFFICULTIES[difficulty_index]      # difficulté de la partie en cours

    snake, food = new_game()
    score = 0
    state = STATE_MENU
    move_interval = difficulty["interval"]  # délai actuel entre deux pas, en ms
    move_timer = 0                          # temps accumulé depuis le dernier pas

    running = True
    while running:
        # Temps écoulé depuis le tour précédent (plafonné pour éviter
        # un grand saut si la fenêtre est gelée un instant)
        dt = min(clock.tick(FPS), move_interval)

        # 1. Événements : l'effet d'une touche dépend de l'état
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if state == STATE_MENU:
                        running = False
                    else:
                        state = STATE_MENU
                elif event.key == pygame.K_RETURN and state in START_STATES:
                    difficulty = DIFFICULTIES[difficulty_index]
                    move_interval = difficulty["interval"]
                    snake, food = new_game()
                    score = 0
                    move_timer = 0
                    state = STATE_PLAYING
                elif event.key == pygame.K_p and state in (STATE_PLAYING, STATE_PAUSED):
                    state = STATE_PAUSED if state == STATE_PLAYING else STATE_PLAYING
                elif event.key in KEY_TO_DIRECTION and state == STATE_MENU:
                    # Dans le menu, gauche et droite changent la difficulté
                    direction = KEY_TO_DIRECTION[event.key]
                    if direction == LEFT:
                        difficulty_index = (difficulty_index - 1) % len(DIFFICULTIES)
                    elif direction == RIGHT:
                        difficulty_index = (difficulty_index + 1) % len(DIFFICULTIES)
                elif event.key in KEY_TO_DIRECTION and state == STATE_PLAYING:
                    snake.turn(KEY_TO_DIRECTION[event.key])

        # 2. Mise à jour : seulement pendant une partie en cours
        if state == STATE_PLAYING:
            move_timer += dt
            while move_timer >= move_interval:
                move_timer -= move_interval

                new_head = snake.next_head()
                grow = new_head == food  # va-t-il manger ?

                # Collisions : on teste AVANT de bouger
                if is_wall(new_head) or snake.hits_body(new_head, grow):
                    state = STATE_GAME_OVER
                    break

                snake.step(grow)

                if grow:
                    score += 1
                    # Le serpent accélère, sans descendre sous le plancher
                    move_interval = max(
                        difficulty["min_interval"],
                        move_interval - difficulty["speedup"],
                    )
                    # Nouveau record : on le mémorise et on le sauvegarde
                    if score > highscores[difficulty["key"]]:
                        highscores[difficulty["key"]] = score
                        save_highscores(highscores)

                    food = spawn_food(set(snake.body))
                    if food is None:  # plus aucune case libre : victoire
                        state = STATE_WON
                        break

        # 3. Dessin
        screen.fill(COLOR_BACKGROUND)

        if state == STATE_MENU:
            menu_difficulty = DIFFICULTIES[difficulty_index]
            draw_menu(screen, menu_difficulty, highscores[menu_difficulty["key"]], fonts)
        else:
            best = highscores[difficulty["key"]]
            draw_header(screen, score, best, difficulty["label"], fonts)
            draw_board(screen)
            if food is not None:
                draw_food(screen, food)
            draw_snake(screen, snake)

            if state == STATE_PLAYING:
                draw_footer(screen, fonts)
            elif state == STATE_PAUSED:
                draw_panel(screen, overlay, "PAUSE", COLOR_TEXT, [
                    ("P : reprendre", COLOR_TEXT_SECONDARY, "small"),
                    ("Échap : menu", COLOR_TEXT_SECONDARY, "small"),
                ], fonts)
            else:  # défaite ou victoire
                if state == STATE_WON:
                    title, title_color = "VICTOIRE", COLOR_SNAKE_HEAD
                else:
                    title, title_color = "GAME OVER", COLOR_FOOD
                draw_panel(screen, overlay, title, title_color, [
                    (f"Score  {score}", COLOR_TEXT, "medium"),
                    (f"Record  {best}", COLOR_TEXT_SECONDARY, "medium"),
                    ("Entrée : rejouer", COLOR_TEXT_SECONDARY, "small"),
                    ("Échap : menu", COLOR_TEXT_SECONDARY, "small"),
                ], fonts)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()