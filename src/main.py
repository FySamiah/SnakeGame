"""Point d'entrée : lance le jeu."""

from .game import Game


def main():
    Game().run()


if __name__ == "__main__":
    main()