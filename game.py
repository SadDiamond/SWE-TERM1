import random
import time
from collections import deque

DEFAULT_SIZE = 16
DEFAULT_HEIGHT = DEFAULT_SIZE
DEFAULT_WIDTH = DEFAULT_SIZE
DEFAULT_MINES = 40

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
        safe_zone = {(safe_row, safe_col)}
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
                        if (
                            not self.revealed[neighbor_row][neighbor_col]
                            and not self.flags[neighbor_row][neighbor_col]
                        ):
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
