from curses_compat import curses
from game import NEIGHBOR_OFFSETS, max_mines_for_size, in_bounds, Minesweeper
import time

MIN_TILE_SIZE = 2
TILE_SIZE = 2
TILE_WIDTH = TILE_SIZE * 2
TILE_HEIGHT = TILE_SIZE
BOARD_TOP = 5
BOARD_LEFT = 2
SLIDER_LENGTH = 20
ROW_GAP = 0


def row_stride(tile_h):
    return tile_h + ROW_GAP


def board_pixel_height(tile_h, rows):
    if rows <= 0:
        return 0
    return rows * tile_h + (rows - 1) * ROW_GAP


def slider_value_from_x(x_pos, slider_start_x, slider_length, min_value, max_value):
    if slider_length <= 1:
        return min_value
    clamped_x = max(slider_start_x, min(x_pos, slider_start_x + slider_length - 1))
    ratio = (clamped_x - slider_start_x) / (slider_length - 1)
    return int(round(min_value + ratio * (max_value - min_value)))




def safe_addstr(stdscr, y, x, text, attr=0):
    max_y, max_x = stdscr.getmaxyx()
    if y < 0 or x < 0 or y >= max_y or x >= max_x:
        return
    max_len = max_x - x
    if max_len <= 0:
        return
    try:
        stdscr.addstr(y, x, text[:max_len], attr)
    except curses.error:
        return


def prompt_player_name(stdscr, company_name):
    prompt_text = "Enter your name: "
    max_len = 20
    name_chars = []
    stdscr.erase()
    safe_addstr(stdscr, 0, 2, f"Welcome to {company_name}")
    safe_addstr(stdscr, 3, 2, prompt_text)
    curses.curs_set(1)
    stdscr.refresh()
    while True:
        ch = stdscr.getch()
        if ch in (10, 13):
            break
        if ch in (curses.KEY_BACKSPACE, 127, 8):
            if name_chars:
                name_chars.pop()
        elif 32 <= ch <= 126:
            if len(name_chars) < max_len:
                name_chars.append(chr(ch))
        safe_addstr(stdscr, 3, 2 + len(prompt_text), " " * max_len)
        safe_addstr(stdscr, 3, 2 + len(prompt_text), "".join(name_chars))
        stdscr.refresh()
    curses.curs_set(0)
    name = "".join(name_chars).strip()
    return name or "Player"


def count_flags(flags):
    return sum(sum(1 for f in row if f) for row in flags)


def visible_board_area(stdscr, top, left, cell_w, cell_h, height, width):
    max_y, max_x = stdscr.getmaxyx()
    cell_w = max(MIN_TILE_SIZE, cell_w)
    cell_h = max(MIN_TILE_SIZE, cell_h)
    stride = row_stride(cell_h)
    rows = max(0, min(height, (max_y - top + ROW_GAP) // stride))
    cols = max(0, min(width, (max_x - left) // cell_w))
    return rows, cols


def build_tile_rows(game, row, col, tile_w, tile_h):
    tile_w = max(MIN_TILE_SIZE, tile_w)
    tile_h = max(MIN_TILE_SIZE, tile_h)
    revealed = game.revealed[row][col]
    flagged = game.flags[row][col]
    value = game.board[row][col]
    reveal_mine = game.game_over and value == -1
    display_revealed = revealed or reveal_mine

    if not display_revealed:
        if flagged:
            content_char = "F"
            fill_char = " "
            attr = curses.color_pair(4) | curses.A_BOLD
        else:
            content_char = " "
            fill_char = "▒"
            attr = curses.A_NORMAL
    else:
        if value == -1:
            content_char = "*"
            fill_char = " "
            attr = curses.color_pair(3) | curses.A_BOLD
        elif value == 0:
            content_char = " "
            fill_char = " "
            attr = curses.color_pair(2)
        else:
            content_char = str(value)
            fill_char = " "
            attr = curses.color_pair(1) | curses.A_BOLD

    rows = []
    center_row = (tile_h - 1) // 2
    center_col = (tile_w - 1) // 2
    for row_index in range(tile_h):
        line = [fill_char] * tile_w
        if row_index == center_row:
            if content_char.strip():
                line[center_col] = content_char[0]
        rows.append("".join(line))

    return rows, attr


def draw_board(
    stdscr,
    game: Minesweeper,
    top=BOARD_TOP,
    left=BOARD_LEFT,
    tile_w=TILE_WIDTH,
    tile_h=TILE_HEIGHT,
    mines=None,
    player_name=None,
    company_name="Hermes",
    show_slider=False,
    highlight_header=False,
):
    tile_w = max(MIN_TILE_SIZE, tile_w)
    tile_h = max(MIN_TILE_SIZE, tile_h)
    stdscr.erase()
    max_y, max_x = stdscr.getmaxyx()
    if game.game_over:
        if game.won:
            status = "You win! (press 'n' for new game, 'q' to quit)"
        else:
            status = "BOOM! You hit a mine. (press 'n' for new game, 'q' to quit)"
    else:
        mines_display = game.actual_mines_count if game.generated else game.mines_count
        elapsed = 0
        if game.start_time is not None:
            end_time = game.end_time if game.end_time is not None else time.time()
            elapsed = int(end_time - game.start_time)
        minutes = elapsed // 60
        seconds = elapsed % 60
        status = (
            f"Mines: {mines_display}  Flags: {count_flags(game.flags)}  "
            f"Time: {minutes:02d}:{seconds:02d}"
        )

    brand_line = company_name
    if player_name:
        brand_line = f"{company_name} - {player_name}"
    header_attr = curses.color_pair(5) | curses.A_BOLD if highlight_header else 0
    safe_addstr(stdscr, 0, 2, brand_line, header_attr)
    safe_addstr(stdscr, 1, 2, status, header_attr)
    if not game.generated:
        safe_addstr(stdscr, 2, 2, "Click any tile to start")
    else:
        safe_addstr(
            stdscr,
            2,
            2,
            "Left-click reveal, Right-click flag, 'n' new, 'q' quit",
        )
    safe_addstr(
        stdscr,
        3,
        2,
        "Difficulty: 1=Easy 2=Medium 3=Hard 4=Custom",
    )
    slider_y = 4
    slider_start_x = 2 + len("Mines: ")
    slider_end_x = slider_start_x + SLIDER_LENGTH - 1
    if mines is not None:
        if show_slider:
            max_mines = max_mines_for_size(game.height)
            ratio = (mines - 1) / max(1, max_mines - 1)
            knob_index = int(round(ratio * (SLIDER_LENGTH - 1)))
            bar_chars = ["-"] * SLIDER_LENGTH
            bar_chars[knob_index] = "|"
            bar = "".join(bar_chars)
            safe_addstr(stdscr, slider_y, 2, f"Mines: {bar} {mines}")
        else:
            safe_addstr(stdscr, slider_y, 2, f"Mines: {mines}")
    needed_rows = BOARD_TOP + board_pixel_height(tile_h, game.height)
    needed_cols = BOARD_LEFT + game.width * tile_w
    if max_y < needed_rows + 2 or max_x < needed_cols:
        safe_addstr(
            stdscr,
            5,
            2,
            f"Resize terminal: need at least {needed_cols}x{needed_rows} (cols x rows)",
            curses.A_BOLD,
        )

    visible_rows, visible_cols = visible_board_area(
        stdscr, top, left, tile_w, tile_h, game.height, game.width
    )

    for row_index in range(visible_rows):
        for col_index in range(visible_cols):
            base_y = top + row_index * row_stride(tile_h)
            base_x = left + col_index * tile_w
            rows, attr = build_tile_rows(game, row_index, col_index, tile_w, tile_h)
            for line_index, line in enumerate(rows):
                safe_addstr(stdscr, base_y + line_index, base_x, line, attr)

    stdscr.refresh()
    if show_slider:
        return slider_y, slider_start_x, slider_end_x
    return None, None, None


def coords_from_mouse(mouse_x, mouse_y, top=BOARD_TOP, left=BOARD_LEFT, tile_w=TILE_WIDTH, tile_h=TILE_HEIGHT):
    tile_w = max(MIN_TILE_SIZE, tile_w)
    tile_h = max(MIN_TILE_SIZE, tile_h)
    if mouse_y < top:
        return None
    row = (mouse_y - top) // row_stride(tile_h)
    if mouse_x < left:
        return None
    col = (mouse_x - left) // tile_w
    return row, col


def reveal_neighbors_if_safe(game, row, col):
    need = game.board[row][col]
    if need <= 0:
        return
    flagged = 0
    for row_offset, col_offset in NEIGHBOR_OFFSETS:
        neighbor_row = row + row_offset
        neighbor_col = col + col_offset
        if in_bounds(neighbor_row, neighbor_col, game.height, game.width):
            if game.flags[neighbor_row][neighbor_col]:
                flagged += 1
    if flagged != need:
        return
    for row_offset, col_offset in NEIGHBOR_OFFSETS:
        neighbor_row = row + row_offset
        neighbor_col = col + col_offset
        if in_bounds(neighbor_row, neighbor_col, game.height, game.width):
            if not game.flags[neighbor_row][neighbor_col]:
                game.reveal(neighbor_row, neighbor_col)


def handle_mouse(game, bstate, row, col):
    if bstate & (curses.BUTTON1_CLICKED | curses.BUTTON1_RELEASED):
        game.reveal(row, col)
    elif bstate & (curses.BUTTON3_CLICKED | curses.BUTTON3_RELEASED):
        game.toggle_flag(row, col)
    elif bstate & (curses.BUTTON2_CLICKED | curses.BUTTON2_RELEASED):
        if game.revealed[row][col] and not game.game_over:
            reveal_neighbors_if_safe(game, row, col)
