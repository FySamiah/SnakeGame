"""Génération de la nourriture."""

import random

from .settings import COLS, ROWS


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