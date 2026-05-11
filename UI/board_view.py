import tkinter as tk
import game_logic

CELL = 75
PAD = 30
PIECE_R = 24

CLR_BG         = "#0D0D1A"
CLR_BOARD_BG   = "#1A1A2E"
CLR_BOARD_LINE = "#3A3A5C"
CLR_P1         = "#1A3A7A"   # azul escuro visível (era igual ao fundo)
CLR_P1_LT      = "#5588DD"   # brilho azul
CLR_P1_SHADOW  = "#0D1E3C"   # sombra azul escura
CLR_P2         = "#E8E8E8"
CLR_P2_DK      = "#AAAAAA"
CLR_P2_SHADOW  = "#999999"
CLR_SELECT     = "#00CC88"
CLR_VALID      = "#FFD700"
CLR_CAPTURE    = "#FF3333"


class BoardView(tk.Canvas):
    def __init__(self, parent, on_click=None, **kwargs):
        w = game_logic.COLS * CELL + PAD * 2 + 40
        h = game_logic.ROWS * CELL + PAD * 2 + 30
        super().__init__(parent, width=w, height=h,
                         bg=CLR_BG, highlightthickness=0, **kwargs)
        self._on_click = on_click
        self.bind("<Button-1>", self._handle_click)

    def set_click_callback(self, fn):
        self._on_click = fn

    def draw(self, board, selected=None, valid_moves=None,
             waiting_capture=False, my_player_id=0):
        self.delete("all")
        self._draw_bg()
        self._draw_grid()
        self._draw_labels()
        self._draw_cells(board, selected, valid_moves, waiting_capture, my_player_id)
        self._draw_border()

    def _handle_click(self, event):
        col = (event.x - PAD) // CELL
        row = (event.y - PAD) // CELL
        if 0 <= row < game_logic.ROWS and 0 <= col < game_logic.COLS and self._on_click:
            self._on_click(row, col)

    def _draw_bg(self):
        bw = game_logic.COLS * CELL
        bh = game_logic.ROWS * CELL
        self.create_rectangle(PAD - 10, PAD - 10, PAD + bw + 10, PAD + bh + 10,
                              fill=CLR_BOARD_BG, outline=CLR_BOARD_LINE, width=2)

    def _draw_grid(self):
        bw = game_logic.COLS * CELL
        bh = game_logic.ROWS * CELL
        for r in range(game_logic.ROWS + 1):
            self.create_line(PAD, PAD + r * CELL, PAD + bw, PAD + r * CELL,
                             fill=CLR_BOARD_LINE, width=1)
        for c in range(game_logic.COLS + 1):
            self.create_line(PAD + c * CELL, PAD, PAD + c * CELL, PAD + bh,
                             fill=CLR_BOARD_LINE, width=1)

    def _draw_labels(self):
        for c in range(game_logic.COLS):
            self.create_text(PAD + c * CELL + CELL // 2, PAD - 14,
                             text=chr(ord('A') + c),
                             fill=CLR_BOARD_LINE, font=("Arial", 10, "bold"))
        for r in range(game_logic.ROWS):
            self.create_text(PAD - 18, PAD + r * CELL + CELL // 2,
                             text=str(r + 1),
                             fill=CLR_BOARD_LINE, font=("Arial", 10, "bold"))

    def _draw_cells(self, board, selected, valid_moves, waiting_capture, my_player_id):
        opp_val = (1 - my_player_id) + 1
        for r in range(game_logic.ROWS):
            for c in range(game_logic.COLS):
                cx = PAD + c * CELL + CELL // 2
                cy = PAD + r * CELL + CELL // 2
                x0 = PAD + c * CELL + 3
                y0 = PAD + r * CELL + 3
                x1 = PAD + c * CELL + CELL - 3
                y1 = PAD + r * CELL + CELL - 3

                if selected == (r, c):
                    self.create_rectangle(x0, y0, x1, y1, fill=CLR_SELECT, outline="")

                if valid_moves and (r, c) in valid_moves:
                    self.create_rectangle(x0, y0, x1, y1, fill=CLR_VALID,
                                          outline="", stipple="gray50")

                pid = board[r][c]
                if pid == 0:
                    self.create_oval(cx - 4, cy - 4, cx + 4, cy + 4,
                                     fill=CLR_BOARD_LINE, outline="")
                else:
                    capturable = waiting_capture and pid == opp_val
                    self._draw_piece(cx, cy, pid, capturable)

    def _draw_piece(self, cx, cy, pid, capturable):
        if capturable:
            self.create_oval(cx - PIECE_R - 5, cy - PIECE_R - 5,
                             cx + PIECE_R + 5, cy + PIECE_R + 5,
                             fill=CLR_CAPTURE, outline="")
        shadow = CLR_P1_SHADOW if pid == 1 else CLR_P2_SHADOW
        self.create_oval(cx - PIECE_R + 3, cy - PIECE_R + 3,
                         cx + PIECE_R + 3, cy + PIECE_R + 3,
                         fill=shadow, outline="")
        base   = CLR_P1   if pid == 1 else CLR_P2
        hilite = CLR_P1_LT if pid == 1 else "#FFFFFF"
        border = "#6699EE" if pid == 1 else CLR_P2_DK
        self.create_oval(cx - PIECE_R, cy - PIECE_R, cx + PIECE_R, cy + PIECE_R,
                         fill=base, outline=border, width=2)
        self.create_oval(cx - PIECE_R + 5, cy - PIECE_R + 5,
                         cx - PIECE_R + 14, cy - PIECE_R + 14,
                         fill=hilite, outline="")
        txt_color = "#FFFFFF" if pid == 1 else "#333333"
        self.create_text(cx, cy, text=str(pid),
                         fill=txt_color, font=("Arial", 10, "bold"))

    def _draw_border(self):
        bw = game_logic.COLS * CELL
        bh = game_logic.ROWS * CELL
        self.create_rectangle(PAD - 10, PAD - 10, PAD + bw + 10, PAD + bh + 10,
                              outline=CLR_BOARD_LINE, width=2, fill="")
