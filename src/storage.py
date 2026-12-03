"""Lecture et écriture des records dans un fichier JSON."""

import json

from .settings import DIFFICULTIES, HIGHSCORE_FILE


def load_highscores(path=HIGHSCORE_FILE):
    """Lit les records. Renvoie toujours un dictionnaire complet :
    un fichier absent ou invalide donne simplement des records à 0."""
    scores = {difficulty["key"]: 0 for difficulty in DIFFICULTIES}
    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, ValueError):  # fichier absent, illisible ou JSON invalide
        return scores

    if isinstance(data, dict):
        for key in scores:
            value = data.get(key)
            if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                scores[key] = value
    return scores


def save_highscores(scores, path=HIGHSCORE_FILE):
    """Écrit les records de façon sûre : fichier temporaire, puis renommage."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp_file = path.with_suffix(".tmp")
        with open(temp_file, "w", encoding="utf-8") as file:
            json.dump(scores, file, indent=2)
        temp_file.replace(path)  # remplace l'ancien fichier d'un coup
    except OSError as error:
        print(f"Impossible de sauvegarder le record : {error}")