"""Tout ce qui se dessine : plateau, serpent, nourriture, textes et écrans."""

import math

import pygame

from .settings import (
    BOARD_HEIGHT, BOARD_RADIUS, BOARD_WIDTH, BOARD_X, BOARD_Y, CARD_RADIUS,
    CARD_WIDTH, CELL_SIZE, COLOR_BOARD, COLOR_BORDER, COLOR_CARD, COLOR_EYE,
    COLOR_FOOD, COLOR_GRID, COLOR_OVERLAY, COLOR_SNAKE, COLOR_SNAKE_HEAD,
    COLOR_SNAKE_TAIL, COLOR_TEXT, COLOR_TEXT_SECONDARY, COLS, DIFFICULTIES,
    FOOD_PADDING, FOOD_PULSE, ROWS, SEGMENT_PADDING, SEGMENT_RADIUS,
    WINDOW_HEIGHT, WINDOW_WIDTH,
)


# ------------------------------------------------------------ Utilitaires

def load_fonts():
    """Crée les polices du jeu. À appeler après pygame.init()."""
    return {
        "small": pygame.font.SysFont("segoeui", 18),
        "medium": pygame.font.SysFont("segoeui", 28),
        "big": pygame.font.SysFont("segoeui", 40),
        "title": pygame.font.SysFont("segoeui", 56),
    }


def make_overlay():
    """Crée la surface semi-transparente qui assombrit le plateau."""
    overlay = pygame.Surface((BOARD_WIDTH, BOARD_HEIGHT), pygame.SRCALPHA)
    pygame.draw.rect(overlay, COLOR_OVERLAY, overlay.get_rect(), border_radius=BOARD_RADIUS)
    return overlay


def lerp_color(color_a, color_b, t):
    """Couleur intermédiaire : t = 0 donne color_a, t = 1 donne color_b."""
    return tuple(round(a + (b - a) * t) for a, b in zip(color_a, color_b))


def cell_rect(col, row, padding):
    """Rectangle écran d'une case, réduit de padding pixels sur chaque bord."""
    return pygame.Rect(
        BOARD_X + col * CELL_SIZE + padding,
        BOARD_Y + row * CELL_SIZE + padding,
        CELL_SIZE - 2 * padding,
        CELL_SIZE - 2 * padding,
    )


def cell_center(col, row):
    """Centre écran d'une case."""
    return (
        BOARD_X + col * CELL_SIZE + CELL_SIZE // 2,
        BOARD_Y + row * CELL_SIZE + CELL_SIZE // 2,
    )


def draw_centered(screen, font, text, color, y):
    """Écrit un texte centré horizontalement dans la fenêtre. Renvoie sa hauteur."""
    surface = font.render(text, True, color)
    screen.blit(surface, (WINDOW_WIDTH // 2 - surface.get_width() // 2, y))
    return surface.get_height()


def draw_card(screen, rect):
    """Rectangle arrondi avec un contour fin."""
    pygame.draw.rect(screen, COLOR_CARD, rect, border_radius=CARD_RADIUS)
    pygame.draw.rect(screen, COLOR_BORDER, rect, width=1, border_radius=CARD_RADIUS)


def draw_pill(screen, rect, fill, text, font, text_color):
    """Bouton aux extrémités rondes, avec un texte centré."""
    pygame.draw.rect(screen, fill, rect, border_radius=rect.height // 2)
    label = font.render(text, True, text_color)
    screen.blit(label, label.get_rect(center=rect.center))


# ------------------------------------------------------------ Plateau

def draw_board(screen):
    """Plateau arrondi, points discrets au centre des cases, contour fin."""
    board_rect = pygame.Rect(BOARD_X, BOARD_Y, BOARD_WIDTH, BOARD_HEIGHT)
    pygame.draw.rect(screen, COLOR_BOARD, board_rect, border_radius=BOARD_RADIUS)

    for col in range(COLS):
        for row in range(ROWS):
            pygame.draw.circle(screen, COLOR_GRID, cell_center(col, row), 2)

    pygame.draw.rect(screen, COLOR_BORDER, board_rect, width=2, border_radius=BOARD_RADIUS)


def draw_snake(screen, snake):
    """Corps continu en dégradé, tête claire avec deux yeux."""
    cells = list(snake.body)
    count = len(cells)

    # Couleur de chaque segment : la tête, puis un dégradé jusqu'à la queue
    colors = [COLOR_SNAKE_HEAD]
    for i in range(1, count):
        colors.append(lerp_color(COLOR_SNAKE, COLOR_SNAKE_TAIL, (i - 1) / max(count - 2, 1)))

    thickness = CELL_SIZE - 2 * SEGMENT_PADDING

    # On dessine de la queue vers la tête : la tête est donc au premier plan
    for i in reversed(range(count)):
        if i < count - 1:
            # Connecteur entre ce segment et le suivant (vers la queue)
            ax, ay = cell_center(*cells[i])
            bx, by = cell_center(*cells[i + 1])
            link = pygame.Rect(min(ax, bx), min(ay, by), abs(ax - bx), abs(ay - by))
            if link.width == 0:
                link.inflate_ip(thickness, 0)
            else:
                link.inflate_ip(0, thickness)
            pygame.draw.rect(screen, colors[i], link)

        rect = cell_rect(*cells[i], SEGMENT_PADDING)
        pygame.draw.rect(screen, colors[i], rect, border_radius=SEGMENT_RADIUS)

    # Yeux : avancés dans la direction du serpent, écartés sur le côté
    dx, dy = snake.direction
    head_x, head_y = cell_center(*cells[0])
    for side in (-1, 1):
        eye = (
            head_x + dx * 4 + (-dy) * 5 * side,
            head_y + dy * 4 + dx * 5 * side,
        )
        pygame.draw.circle(screen, COLOR_EYE, eye, 3)


def draw_food(screen, food):
    """Nourriture : un disque corail qui pulse, avec un halo lumineux."""
    center = cell_center(*food)
    pulse = math.sin(pygame.time.get_ticks() / 300) * FOOD_PULSE
    radius = round(CELL_SIZE // 2 - FOOD_PADDING + pulse)

    glow_radius = radius + 6
    glow = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
    pygame.draw.circle(glow, (*COLOR_FOOD, 55), (glow_radius, glow_radius), glow_radius)
    screen.blit(glow, (center[0] - glow_radius, center[1] - glow_radius))

    pygame.draw.circle(screen, COLOR_FOOD, center, radius)


# ------------------------------------------------------------ Écrans

def draw_header(screen, score, best, difficulty_label, fonts):
    """Carte du score à gauche, difficulté au centre, carte du record à droite."""
    right_edge = BOARD_X + BOARD_WIDTH
    cards = [
        (BOARD_X, "SCORE", str(score), COLOR_TEXT),
        (right_edge - CARD_WIDTH, "RECORD", str(best), COLOR_SNAKE_HEAD),
    ]
    for x, label, value, color in cards:
        draw_card(screen, pygame.Rect(x, 16, CARD_WIDTH, 70))
        screen.blit(fonts["small"].render(label, True, COLOR_TEXT_SECONDARY), (x + 16, 20))
        screen.blit(fonts["medium"].render(value, True, color), (x + 16, 40))

    text = difficulty_label.upper()
    width = fonts["small"].size(text)[0] + 32
    pill = pygame.Rect(0, 0, width, 32)
    pill.center = (WINDOW_WIDTH // 2, 51)
    draw_pill(screen, pill, COLOR_CARD, text, fonts["small"], COLOR_TEXT_SECONDARY)


def draw_footer(screen, fonts):
    """Indications de commandes sous le plateau."""
    text = "Flèches / ZQSD / WASD : bouger     P : pause     Échap : menu"
    y = BOARD_Y + BOARD_HEIGHT + 30
    draw_centered(screen, fonts["small"], text, COLOR_TEXT_SECONDARY, y)


def draw_menu(screen, difficulty, best, fonts):
    """Écran d'accueil : titre, choix de la difficulté, bouton Jouer."""
    # Titre en deux couleurs, centré
    part_one = fonts["title"].render("SNAKE ", True, COLOR_TEXT)
    part_two = fonts["title"].render("MINIMAL", True, COLOR_SNAKE)
    x = WINDOW_WIDTH // 2 - (part_one.get_width() + part_two.get_width()) // 2
    screen.blit(part_one, (x, 190))
    screen.blit(part_two, (x + part_one.get_width(), 190))

    # Trois boutons de difficulté : le choix actif est rempli en vert
    draw_centered(screen, fonts["small"], "DIFFICULTÉ", COLOR_TEXT_SECONDARY, 320)
    button_width, gap = 120, 12
    total = len(DIFFICULTIES) * button_width + (len(DIFFICULTIES) - 1) * gap
    start_x = WINDOW_WIDTH // 2 - total // 2
    for i, level in enumerate(DIFFICULTIES):
        rect = pygame.Rect(start_x + i * (button_width + gap), 350, button_width, 44)
        if level["key"] == difficulty["key"]:
            draw_pill(screen, rect, COLOR_SNAKE, level["label"], fonts["small"], COLOR_EYE)
        else:
            draw_pill(screen, rect, COLOR_CARD, level["label"], fonts["small"],
                      COLOR_TEXT_SECONDARY)

    if best > 0:
        draw_centered(screen, fonts["small"], f"Record : {best}", COLOR_TEXT_SECONDARY, 410)
    draw_centered(screen, fonts["small"], "Gauche / Droite : changer",
                  COLOR_TEXT_SECONDARY, 440)

    # Bouton Jouer
    play = pygame.Rect(0, 0, 260, 52)
    play.center = (WINDOW_WIDTH // 2, 525)
    draw_pill(screen, play, COLOR_SNAKE_HEAD, "Entrée : jouer", fonts["medium"], COLOR_EYE)

    draw_centered(screen, fonts["small"], "Flèches, ZQSD ou WASD pour diriger",
                  COLOR_TEXT_SECONDARY, 590)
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