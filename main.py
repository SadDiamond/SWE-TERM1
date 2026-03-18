from curses_compat import curses
from game import Minesweeper, clamp_mines, max_mines_for_size, settings_for_difficulty
from ui import (
    coords_from_mouse,
    draw_board,
    handle_mouse,
    prompt_player_name,
    slider_value_from_x,
)
COMPANY_NAME = "Hermes"
EASTER_EGG_NAMES = {
    "yipstein": "chinese",
}


def main(stdscr):
    curses.curs_set(0)
    curses.mousemask(curses.ALL_MOUSE_EVENTS)
    curses.mouseinterval(0)
    stdscr.timeout(30)
    stdscr.keypad(True)
    curses.use_default_colors()
    curses.start_color()
    curses.init_pair(1, curses.COLOR_BLUE, -1)   # numbers
    curses.init_pair(2, curses.COLOR_WHITE, -1)  # empty revealed
    curses.init_pair(3, curses.COLOR_RED, -1)    # mine
    curses.init_pair(4, curses.COLOR_YELLOW, -1) # flag
    curses.init_pair(5, curses.COLOR_CYAN, -1)  # ad text

    player_name = prompt_player_name(stdscr, COMPANY_NAME)
    _name_lower = player_name.strip().lower()
    easter_egg_name = EASTER_EGG_NAMES.get(_name_lower)
    current_difficulty = "medium"
    height, width, mines = settings_for_difficulty(current_difficulty)
    mines = clamp_mines(height, mines)
    game = Minesweeper(height=height, width=width, mines=mines)

    last_cell = None
    slider_y, slider_start_x, slider_end_x = draw_board(
        stdscr,
        game,
        mines=mines,
        player_name=player_name,
        company_name=COMPANY_NAME,
        show_slider=False,
        easter_egg_name=easter_egg_name,
    )

    while True:
        try:
            ch = stdscr.getch()
        except KeyboardInterrupt:
            break

        if ch == curses.KEY_MOUSE:
            try:
                _, mx, my, _, bstate = curses.getmouse()
            except Exception:
                continue
            if (
                current_difficulty == "custom"
                and slider_y is not None
                and my == slider_y
                and slider_start_x <= mx <= slider_end_x
            ):
                max_mines = max_mines_for_size(game.height)
                mines = slider_value_from_x(mx, slider_start_x, slider_end_x - slider_start_x + 1, 1, max_mines)
                game = Minesweeper(height=game.height, width=game.width, mines=mines)
                last_cell = None
                slider_y, slider_start_x, slider_end_x = draw_board(
                    stdscr,
                    game,
                    mines=mines,
                    player_name=player_name,
                    company_name=COMPANY_NAME,
                    show_slider=True,
                    easter_egg_name=easter_egg_name,
                )
                continue
            coords = coords_from_mouse(mx, my)
            if not coords:
                continue
            row, col = coords
            last_cell = (row, col)
            if 0 <= row < game.height and 0 <= col < game.width:
                if not game.game_over:
                    handle_mouse(game, bstate, row, col)

        elif ch in (ord('q'), ord('Q')):
            break
        elif ch in (ord('n'), ord('N')):
            game.reset()
        elif ch in (ord('1'), ord('2'), ord('3'), ord('4')):
            if ch == ord('1'):
                current_difficulty = "easy"
                height, width, mines = settings_for_difficulty(current_difficulty)
                mines = clamp_mines(height, mines)
                game = Minesweeper(height=height, width=width, mines=mines)
            elif ch == ord('2'):
                current_difficulty = "medium"
                height, width, mines = settings_for_difficulty(current_difficulty)
                mines = clamp_mines(height, mines)
                game = Minesweeper(height=height, width=width, mines=mines)
            elif ch == ord('3'):
                current_difficulty = "hard"
                height, width, mines = settings_for_difficulty(current_difficulty)
                mines = clamp_mines(height, mines)
                game = Minesweeper(height=height, width=width, mines=mines)
            else:
                current_difficulty = "custom"
                height, width = game.height, game.width
                mines = clamp_mines(height, mines)
                game = Minesweeper(height=height, width=width, mines=mines)
        elif ch in (ord('f'), ord('F')):
            if last_cell:
                row, col = last_cell
                if 0 <= row < game.height and 0 <= col < game.width:
                    game.toggle_flag(row, col)
        slider_y, slider_start_x, slider_end_x = draw_board(
            stdscr,
            game,
            mines=mines,
            player_name=player_name,
            company_name=COMPANY_NAME,
            show_slider=(current_difficulty == "custom"),
            easter_egg_name=easter_egg_name,
        )


def run():
    try:
        curses.wrapper(main)
    except Exception as exc:
        print("Error running Minesweeper:\n", exc)
        raise
