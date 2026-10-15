"""Tests des règles du jeu. Aucune fenêtre n'est ouverte."""

import json
from collections import deque

from src import food as food_module
from src.food import spawn_food
from src.settings import COLS, ROWS
from src.snake import DOWN, LEFT, RIGHT, UP, Snake, is_wall
from src.storage import load_highscores, save_highscores


def make_snake(cells, direction=RIGHT):
    """Crée un serpent à partir d'une liste de cases (tête en premier)."""
    snake = Snake(0, 0, 1)
    snake.body = deque(cells)
    snake.direction = direction
    return snake


# ---------------------------------------------------------------- Murs

def test_is_wall_inside_board():
    assert not is_wall((0, 0))
    assert not is_wall((COLS - 1, ROWS - 1))


def test_is_wall_outside_board():
    assert is_wall((-1, 0))
    assert is_wall((0, -1))
    assert is_wall((COLS, 0))
    assert is_wall((0, ROWS))


# ----------------------------------------------------------- Directions

def test_snake_starts_with_three_segments_facing_right():
    snake = Snake(10, 10, 3)
    assert list(snake.body) == [(10, 10), (9, 10), (8, 10)]
    assert snake.direction == RIGHT


def test_cannot_reverse_direction():
    snake = Snake(10, 10, 3)
    snake.turn(LEFT)
    assert len(snake.pending) == 0


def test_same_direction_is_ignored():
    snake = Snake(10, 10, 3)
    snake.turn(RIGHT)
    assert len(snake.pending) == 0


def test_valid_turn_is_queued():
    snake = Snake(10, 10, 3)
    snake.turn(UP)
    assert list(snake.pending) == [UP]


def test_fast_double_turn_cannot_cause_reversal():
    """Haut puis Gauche entre deux pas : Gauche est comparé à Haut, pas à Droite."""
    snake = Snake(10, 10, 3)
    snake.turn(UP)
    snake.turn(LEFT)
    snake.step()
    snake.step()
    assert snake.head == (9, 9)
    assert len(set(snake.body)) == len(snake.body)  # aucun segment superposé


def test_opposite_of_queued_turn_is_refused():
    snake = Snake(10, 10, 3)
    snake.turn(UP)
    snake.turn(DOWN)  # opposé à l'ordre précédent
    assert list(snake.pending) == [UP]


def test_pending_queue_is_limited_to_two():
    snake = Snake(10, 10, 3)
    snake.turn(UP)
    snake.turn(LEFT)
    snake.turn(DOWN)
    assert len(snake.pending) == 2


# ------------------------------------------------------ Mouvement, croissance

def test_step_moves_head_and_keeps_length():
    snake = Snake(10, 10, 3)
    snake.step()
    assert list(snake.body) == [(11, 10), (10, 10), (9, 10)]


def test_step_with_grow_adds_one_segment():
    snake = Snake(10, 10, 3)
    snake.step(grow=True)
    assert list(snake.body) == [(11, 10), (10, 10), (9, 10), (8, 10)]


def test_next_head_does_not_move_snake():
    snake = Snake(10, 10, 3)
    before = list(snake.body)
    assert snake.next_head() == (11, 10)
    assert list(snake.body) == before


def test_next_head_uses_queued_direction():
    snake = Snake(10, 10, 3)
    snake.turn(UP)
    assert snake.next_head() == (10, 9)


# ------------------------------------------------------------ Collisions

def test_hits_body():
    snake = make_snake([(5, 5), (5, 6), (4, 6), (4, 5), (4, 4)])
    assert snake.hits_body((4, 5), grow=False)


def test_free_cell_is_not_a_hit():
    snake = Snake(10, 10, 3)
    assert not snake.hits_body((11, 10), grow=False)


def test_tail_cell_is_free_when_not_growing():
    """La queue part au même moment : la tête peut entrer sur sa case."""
    snake = make_snake([(5, 5), (5, 6), (6, 6), (6, 5)])
    assert not snake.hits_body((6, 5), grow=False)


def test_tail_cell_is_a_hit_when_growing():
    """La queue reste en place : entrer sur sa case est une collision."""
    snake = make_snake([(5, 5), (5, 6), (6, 6), (6, 5)])
    assert snake.hits_body((6, 5), grow=True)


# ------------------------------------------------------------ Nourriture

def test_food_never_spawns_on_snake():
    snake = Snake(10, 10, 3)
    occupied = set(snake.body)
    for _ in range(300):
        assert spawn_food(occupied) not in occupied


def test_food_is_inside_board():
    for _ in range(300):
        assert not is_wall(spawn_food(set()))


def test_food_found_when_only_one_cell_is_free():
    full = {(c, r) for c in range(COLS) for r in range(ROWS)}
    assert spawn_food(full - {(3, 4)}) == (3, 4)


def test_food_is_none_when_board_is_full():
    full = {(c, r) for c in range(COLS) for r in range(ROWS)}
    assert spawn_food(full) is None


def test_food_on_tiny_board(monkeypatch):
    """Grille réduite à 3 x 3 : une seule case libre."""
    monkeypatch.setattr(food_module, "COLS", 3)
    monkeypatch.setattr(food_module, "ROWS", 3)
    occupied = {(c, r) for c in range(3) for r in range(3)} - {(2, 1)}
    assert food_module.spawn_food(occupied) == (2, 1)


# ------------------------------------------------------------ Sauvegarde

def test_load_missing_file_gives_zeros(tmp_path):
    scores = load_highscores(tmp_path / "absent.json")
    assert scores == {"easy": 0, "normal": 0, "hard": 0}


def test_save_then_load(tmp_path):
    path = tmp_path / "scores.json"
    save_highscores({"easy": 4, "normal": 12, "hard": 7}, path)
    assert load_highscores(path) == {"easy": 4, "normal": 12, "hard": 7}


def test_save_creates_missing_folder(tmp_path):
    path = tmp_path / "data" / "scores.json"
    save_highscores({"easy": 1, "normal": 2, "hard": 3}, path)
    assert path.exists()


def test_corrupted_file_gives_zeros(tmp_path):
    path = tmp_path / "scores.json"
    path.write_text("abc", encoding="utf-8")
    assert load_highscores(path) == {"easy": 0, "normal": 0, "hard": 0}


def test_invalid_values_are_ignored(tmp_path):
    path = tmp_path / "scores.json"
    path.write_text(json.dumps({"easy": -5, "normal": "x", "hard": True}), encoding="utf-8")
    assert load_highscores(path) == {"easy": 0, "normal": 0, "hard": 0}


def test_partial_file_is_completed(tmp_path):
    path = tmp_path / "scores.json"
    path.write_text(json.dumps({"normal": 9}), encoding="utf-8")
    assert load_highscores(path) == {"easy": 0, "normal": 9, "hard": 0}