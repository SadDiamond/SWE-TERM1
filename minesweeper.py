import curses
import random
import sys
import time
from collections import deque


DEFAULT_SIZE = 16
DEFAULT_HEIGHT = DEFAULT_SIZE
DEFAULT_WIDTH = DEFAULT_SIZE
DEFAULT_MINES = 40
MIN_TILE_SIZE = 2
TILE_SIZE = 2
TILE_WIDTH = TILE_SIZE * 2
TILE_HEIGHT = TILE_SIZE
BOARD_TOP = 5
BOARD_LEFT = 2
SLIDER_LENGTH = 20
ROW_GAP = 0

NEIGHBOR_OFFSETS = [
    (row_offset, col_offset)
    for row_offset in (-1, 0, 1)
    for col_offset in (-1, 0, 1)
    if not (row_offset == 0 and col_offset == 0)
]


DIFFICULTY_LEVELS = {
    "easy": {"size": 10, "mine_ratio": 0.12},
    "medium": {"size": 16, "mine_ratio": 0.17},
    "hard": {"size": 22, "mine_ratio": 0.22},
}


def settings_for_difficulty(level):
    config = DIFFICULTY_LEVELS.get(level, DIFFICULTY_LEVELS["medium"])
    size = config["size"]
    mines = max(1, int(size * size * config["mine_ratio"]))
    return size, size, mines


def max_mines_for_size(board_size):
    return max(1, board_size * board_size - 10)


def clamp_mines(board_size, mines):
    max_mines = max_mines_for_size(board_size)
    return max(1, min(mines, max_mines))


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


def in_bounds(row, col, height, width):
    return 0 <= row < height and 0 <= col < width


class Minesweeper:
    def __init__(self, height=DEFAULT_HEIGHT, width=DEFAULT_WIDTH, mines=DEFAULT_MINES):
        self.height = height
        self.width = width
        self.mines_count = mines
        self.reset()

    def reset(self):
        self.game_over = False
        self.won = False
        self.generated = False
        self.actual_mines_count = 0
        self.start_time = None
        self.end_time = None
        self.flags = [[False] * self.width for _ in range(self.height)]
        self.revealed = [[False] * self.width for _ in range(self.height)]
        self.board = [[0] * self.width for _ in range(self.height)]
        self.mines = set()

    def _place_mines(self, safe_row, safe_col):
        safe_zone = set()
        for row_offset, col_offset in NEIGHBOR_OFFSETS:
            neighbor_row = safe_row + row_offset
            neighbor_col = safe_col + col_offset
            if in_bounds(neighbor_row, neighbor_col, self.height, self.width):
                safe_zone.add((neighbor_row, neighbor_col))

        coords = [
            (row, col)
            for row in range(self.height)
            for col in range(self.width)
            if (row, col) not in safe_zone
        ]
        mines_to_place = min(self.mines_count, len(coords))
        mines = random.sample(coords, k=mines_to_place)
        self.mines = set(mines)
        self.actual_mines_count = mines_to_place
        for row, col in mines:
            self.board[row][col] = -1

    def _compute_neighbors(self):
        for row in range(self.height):
            for col in range(self.width):
                if self.board[row][col] == -1:
                    continue
                count = 0
                for row_offset, col_offset in NEIGHBOR_OFFSETS:
                    neighbor_row = row + row_offset
                    neighbor_col = col + col_offset
                    if in_bounds(neighbor_row, neighbor_col, self.height, self.width):
                        if self.board[neighbor_row][neighbor_col] == -1:
                            count += 1
                self.board[row][col] = count

    def toggle_flag(self, row, col):
        if self.revealed[row][col] or self.game_over:
            return
        self.flags[row][col] = not self.flags[row][col]
        self._check_win()

    def reveal(self, row, col):
        if self.game_over or self.flags[row][col] or self.revealed[row][col]:
            return

        if not self.generated:
            self._place_mines(row, col)
            self._compute_neighbors()
            self.generated = True
            self.start_time = time.time()

        if self.board[row][col] == -1:
            self.revealed[row][col] = True
            self.game_over = True
            self.won = False
            self.end_time = time.time()
            return

        queue = deque([(row, col)])
        while queue:
            current_row, current_col = queue.popleft()
            if self.revealed[current_row][current_col] or self.flags[current_row][current_col]:
                continue
            self.revealed[current_row][current_col] = True
            if self.board[current_row][current_col] == 0:
                for row_offset, col_offset in NEIGHBOR_OFFSETS:
                    neighbor_row = current_row + row_offset
                    neighbor_col = current_col + col_offset
                    if in_bounds(neighbor_row, neighbor_col, self.height, self.width):
                        if not self.revealed[neighbor_row][neighbor_col] and not self.flags[neighbor_row][neighbor_col]:
                            queue.append((neighbor_row, neighbor_col))

        self._check_win()

    def _check_win(self):
        if not self.generated:
            return
        for row in range(self.height):
            for col in range(self.width):
                if self.board[row][col] != -1 and not self.revealed[row][col]:
                    return
                if self.flags[row][col] and self.board[row][col] != -1:
                    return
        flagged_mines = 0
        for row in range(self.height):
            for col in range(self.width):
                if self.flags[row][col] and self.board[row][col] == -1:
                    flagged_mines += 1
        if flagged_mines != self.actual_mines_count:
            return
        self.game_over = True
        self.won = True
        if self.end_time is None:
            self.end_time = time.time()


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

    safe_addstr(stdscr, 0, 2, status)
    if not game.generated:
        safe_addstr(stdscr, 1, 2, "Click any tile to start")
    else:
        safe_addstr(
            stdscr,
            1,
            2,
            "Left-click reveal, Right-click flag, 'n' new, 'q' quit",
        )
    safe_addstr(
        stdscr,
        2,
        2,
        "Difficulty: 1=Easy 2=Medium 3=Hard",
    )
    slider_y = 3
    if mines is not None:
        max_mines = max_mines_for_size(game.height)
        slider_start_x = 2 + len("Mines: ")
        slider_end_x = slider_start_x + SLIDER_LENGTH - 1
        if max_x > slider_end_x + 6:
            ratio = (mines - 1) / max(1, max_mines - 1)
            knob_index = int(round(ratio * (SLIDER_LENGTH - 1)))
            bar_chars = ["-"] * SLIDER_LENGTH
            bar_chars[knob_index] = "|"
            bar = "".join(bar_chars)
            safe_addstr(stdscr, slider_y, 2, f"Mines: {bar} {mines}")
        else:
            safe_addstr(stdscr, slider_y, 2, f"Mines: {mines}")
    else:
        slider_start_x = 2 + len("Mines: ")
        slider_end_x = slider_start_x + SLIDER_LENGTH - 1
    needed_rows = BOARD_TOP + board_pixel_height(tile_h, game.height)
    needed_cols = BOARD_LEFT + game.width * tile_w
    if max_y < needed_rows + 2 or max_x < needed_cols:
        safe_addstr(
            stdscr,
            4,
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
    return slider_y, slider_start_x, slider_end_x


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

    current_difficulty = "medium"
    height, width, mines = settings_for_difficulty(current_difficulty)
    mines = clamp_mines(height, mines)
    game = Minesweeper(height=height, width=width, mines=mines)

    last_cell = None
    slider_y, slider_start_x, slider_end_x = draw_board(stdscr, game, mines=mines)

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
            if my == slider_y and slider_start_x <= mx <= slider_end_x:
                max_mines = max_mines_for_size(game.height)
                mines = slider_value_from_x(mx, slider_start_x, SLIDER_LENGTH, 1, max_mines)
                game = Minesweeper(height=game.height, width=game.width, mines=mines)
                last_cell = None
                slider_y, slider_start_x, slider_end_x = draw_board(stdscr, game, mines=mines)
                continue
            coords = coords_from_mouse(mx, my)
            if not coords:
                continue
            row, col = coords
            last_cell = (row, col)
            if not in_bounds(row, col, game.height, game.width):
                continue
            if not game.game_over:
                handle_mouse(game, bstate, row, col)

        elif ch in (ord('q'), ord('Q')):
            break
        elif ch in (ord('n'), ord('N')):
            game.reset()
        elif ch in (ord('1'), ord('2'), ord('3')):
            if ch == ord('1'):
                current_difficulty = "easy"
            elif ch == ord('2'):
                current_difficulty = "medium"
            else:
                current_difficulty = "hard"
            height, width, mines = settings_for_difficulty(current_difficulty)
            mines = clamp_mines(height, mines)
            game = Minesweeper(height=height, width=width, mines=mines)
        elif ch in (ord('f'), ord('F')):
            if last_cell:
                row, col = last_cell
                if in_bounds(row, col, game.height, game.width):
                    game.toggle_flag(row, col)
        slider_y, slider_start_x, slider_end_x = draw_board(stdscr, game, mines=mines)


if __name__ == '__main__':
    try:
        curses.wrapper(main)
    except Exception as e:
        print("Error running Minesweeper:\n", e)
        sys.exit(1)
