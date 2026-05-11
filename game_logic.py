ROWS = 5
COLS = 6
TOTAL_PIECES = 12


def in_bounds(row, col):
    return 0 <= row < ROWS and 0 <= col < COLS


def is_adjacent(r1, c1, r2, c2):
    return (abs(r1 - r2) == 1 and c1 == c2) or (abs(c1 - c2) == 1 and r1 == r2)


def all_placed(pieces_placed):
    return all(p >= TOTAL_PIECES for p in pieces_placed)


def count_pieces(board, player_id):
    val = player_id + 1
    return sum(board[r][c] == val for r in range(ROWS) for c in range(COLS))


def _count_line(board, row, col, pid, dr, dc):
    count = 1
    for d in (-1, 1):
        r, c = row + d * dr, col + d * dc
        while in_bounds(r, c) and board[r][c] == pid:
            count += 1
            r += d * dr
            c += d * dc
    return count


def makes_line3(board, row, col, player_id):
    pid = player_id + 1
    return (_count_line(board, row, col, pid, 0, 1) >= 3 or
            _count_line(board, row, col, pid, 1, 0) >= 3)
