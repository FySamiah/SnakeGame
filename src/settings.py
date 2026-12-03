"""Constantes du jeu : dimensions, couleurs, vitesses, difficultés, chemins."""

import os
import sys
from pathlib import Path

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
COLOR_CARD = (30, 34, 48)          # fond des cartes et des boutons
COLOR_BORDER = (44, 49, 68)        # contours fins
COLOR_SNAKE_TAIL = (62, 140, 98)   # couleur du bout de la queue
COLOR_EYE = (15, 17, 26)           # yeux du serpent

BOARD_RADIUS = 12    # arrondi des coins du plateau
SEGMENT_PADDING = 3  # espace entre un segment et le bord de sa case
SEGMENT_RADIUS = 9   # arrondi des segments
FOOD_PADDING = 5     # la nourriture est un peu plus petite qu'un segment
FOOD_PULSE = 1.5     # amplitude de la pulsation, en 
CARD_RADIUS = 14     # arrondi des cartes
CARD_WIDTH = 150     # largeur des cartes score et record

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
# settings.py est dans src/, donc la racine du projet est deux niveaux plus haut
PROJECT_ROOT = Path(__file__).resolve().parent.parent

if getattr(sys, "frozen", False):
    # Version .exe : dossier de données de l'utilisateur
    DATA_DIR = Path(os.environ.get("APPDATA", Path.home())) / "SnakeMinimal"
else:
    # Version développement : dossier data/ du projet
    DATA_DIR = PROJECT_ROOT / "data"

HIGHSCORE_FILE = DATA_DIR / "highscore.json"