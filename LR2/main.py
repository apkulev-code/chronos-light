from game import run_game
from level_files import load_level, save_result


def main() -> None:
    try:
        level = load_level()
    except ValueError as error:
        run_game(None, load_error=str(error))
        return
    run_game(level, save_result=save_result)


if __name__ == "__main__":
    main()
