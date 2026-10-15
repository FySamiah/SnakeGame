"""Logique du serpent. Aucun dessin ici : seulement des positions."""

from collections import deque

from .settings import COLS, ROWS

# --- Directions : (dx, dy) ---
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)


def is_wall(cell):
    """Vrai si la case est en dehors du plateau."""
    col, row = cell
    return not (0 <= col < COLS and 0 <= row < ROWS)


class Snake:
    """Le serpent : une file de cases, body[0] = tête, body[-1] = queue."""

    def __init__(self, start_col, start_row, length):
        self.direction = RIGHT
        self.pending = deque()   # ordres de direction en attente (2 maximum)
        self.body = deque()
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