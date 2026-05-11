import tkinter as tk
from tkinter import scrolledtext, messagebox
import threading
import time
import xmlrpc.client
import game_logic
from .board_view import BoardView

CLR_BG     = "#0D0D1A"
CLR_PANEL  = "#12122A"
CLR_ACCENT = "#5555FF"
CLR_TEXT   = "#CCCCEE"
CLR_GOLD   = "#FFD700"


class GameWindow(tk.Toplevel):
    def __init__(self, parent, proxy, url, player_id, player_name):
        super().__init__(parent)
        self.proxy       = proxy
        self.poll_proxy  = xmlrpc.client.ServerProxy(url, allow_none=True)
        self.player_id   = player_id
        self.player_name = player_name

        self.board          = [[0] * game_logic.COLS for _ in range(game_logic.ROWS)]
        self.phase          = "PLACEMENT"
        self.my_turn        = False
        self.waiting_capture = False
        self.selected       = None
        self.opp_name       = "Oponente"
        self.game_over      = False
        self.pieces_placed  = [0, 0]

        self.title(f"DARA-RMI — {player_name} (Jogador {player_id + 1})")
        self.configure(bg=CLR_BG)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_ui()
        self._start_polling()
        self._set_status("Aguardando oponente conectar...")

    # ── UI ──────────────────────────────────────────────────────────────────

    def _build_ui(self):
        main = tk.Frame(self, bg=CLR_BG)
        main.pack(padx=10, pady=10)

        self.board_view = BoardView(main, on_click=self._on_click)
        self.board_view.pack(side="left", padx=(0, 10))
        self.board_view.draw(self.board, my_player_id=self.player_id)

        right = tk.Frame(main, bg=CLR_BG)
        right.pack(side="left", fill="y")

        # Status panel
        sf = tk.Frame(right, bg=CLR_PANEL, relief="solid", bd=1)
        sf.pack(fill="x", pady=(0, 8))
        tk.Frame(sf, bg=CLR_ACCENT, height=2).pack(fill="x")
        inner = tk.Frame(sf, bg=CLR_PANEL, padx=12, pady=8)
        inner.pack(fill="x")

        self.lbl_turn = tk.Label(inner, text="Aguardando...",
                                  bg=CLR_PANEL, fg=CLR_GOLD,
                                  font=("Arial", 13, "bold"), anchor="w")
        self.lbl_turn.pack(fill="x")

        self.lbl_phase = tk.Label(inner, text="Fase: Colocação",
                                   bg=CLR_PANEL, fg=CLR_TEXT,
                                   font=("Arial", 11), anchor="w")
        self.lbl_phase.pack(fill="x", pady=(2, 0))

        self.lbl_my_pieces = tk.Label(
            inner, text=f"Suas peças: {game_logic.TOTAL_PIECES} p/ colocar",
            bg=CLR_PANEL, fg="#88FFCC", font=("Arial", 10), anchor="w")
        self.lbl_my_pieces.pack(fill="x", pady=(4, 0))

        self.lbl_opp_pieces = tk.Label(
            inner, text=f"Oponente: {game_logic.TOTAL_PIECES} p/ colocar",
            bg=CLR_PANEL, fg="#FF8888", font=("Arial", 10), anchor="w")
        self.lbl_opp_pieces.pack(fill="x")

        self.lbl_status = tk.Label(inner, text="Conectando...",
                                    bg=CLR_PANEL, fg="#AAAAAA",
                                    font=("Arial", 10, "italic"), anchor="w",
                                    wraplength=230, justify="left")
        self.lbl_status.pack(fill="x", pady=(6, 0))

        # Resign
        tk.Button(right, text="Desistir", command=self._resign,
                  bg="#AA2222", fg="white", font=("Arial", 10, "bold"),
                  relief="flat", padx=8, cursor="hand2").pack(fill="x", pady=(0, 8))

        # Chat
        tk.Label(right, text="CHAT", bg=CLR_BG, fg=CLR_ACCENT,
                 font=("Arial", 11, "bold"), anchor="w").pack(fill="x")

        self.chat_area = scrolledtext.ScrolledText(
            right, width=30, height=12, state="disabled",
            bg="#12121E", fg=CLR_TEXT, font=("Courier", 10),
            relief="solid", bd=1, wrap="word")
        self.chat_area.pack(fill="both", expand=True)

        input_row = tk.Frame(right, bg=CLR_BG)
        input_row.pack(fill="x", pady=(4, 0))

        self.chat_entry = tk.Entry(input_row, bg=CLR_PANEL, fg=CLR_TEXT,
                                    insertbackground=CLR_TEXT, relief="solid", bd=1,
                                    font=("Arial", 11))
        self.chat_entry.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.chat_entry.bind("<Return>", lambda _: self._send_chat())

        tk.Button(input_row, text="Enviar", command=self._send_chat,
                  bg=CLR_ACCENT, fg="white", relief="flat",
                  font=("Arial", 10, "bold"), padx=8, cursor="hand2").pack(side="right")

    # ── Polling ─────────────────────────────────────────────────────────────

    def _start_polling(self):
        t = threading.Thread(target=self._poll_loop, daemon=True, name="Polling")
        t.start()

    def _poll_loop(self):
        while not self.game_over:
            try:
                events = self.poll_proxy.get_events(self.player_id)
                for event in events:
                    try:
                        self.after(0, self._process_event, dict(event))
                    except Exception:
                        return
            except Exception:
                pass
            time.sleep(0.05)

    # ── Event processing ────────────────────────────────────────────────────

    def _process_event(self, event):
        t = event.get("type")

        if t == "names":
            opp_id = 1 - self.player_id
            self.opp_name = event["p0"] if opp_id == 0 else event["p1"]
            self.lbl_opp_pieces.config(
                text=f"{self.opp_name}: {game_logic.TOTAL_PIECES} p/ colocar")

        elif t == "start":
            self.my_turn = (event["starter"] == self.player_id)
            self._update_turn_label()
            self._set_status("Sua vez! Clique para colocar uma peça." if self.my_turn
                             else "Aguardando jogada do oponente...")

        elif t == "turn":
            self.my_turn = (event["player_id"] == self.player_id)
            self.selected = None
            self._update_turn_label()
            self._refresh_board()
            if self.my_turn:
                if self.phase == "PLACEMENT":
                    self._set_status("Clique para colocar uma peça.")
                else:
                    self._set_status("Selecione uma peça para mover.")

        elif t == "phase":
            self.phase = event["phase"]
            self.lbl_phase.config(text="Fase: Movimentação")
            self._update_piece_labels()

        elif t == "place":
            pid = event["player_id"]
            self.board[event["row"]][event["col"]] = pid + 1
            self.pieces_placed[pid] += 1
            self._update_piece_labels()
            self._refresh_board()

        elif t == "move":
            r1, c1, r2, c2 = event["r1"], event["c1"], event["r2"], event["c2"]
            self.board[r2][c2] = self.board[r1][c1]
            self.board[r1][c1] = 0
            self._refresh_board()

        elif t == "line3":
            self.waiting_capture = True
            if event["player_id"] == self.player_id:
                self._set_status("Linha de 3! Clique na peça do oponente para capturar.")
            else:
                self._set_status("Oponente formou linha de 3 e irá capturar uma sua peça.")
            self._refresh_board()

        elif t == "capture":
            self.board[event["row"]][event["col"]] = 0
            self.waiting_capture = False
            self._update_piece_labels()
            self._refresh_board()

        elif t == "chat":
            self._add_chat(event["sender"], event["text"])

        elif t == "winner":
            self.game_over = True
            is_me = (event["player_id"] == self.player_id)
            msg = "Você venceu!" if is_me else f"{event['name']} venceu!"
            self._set_status(msg)
            self.lbl_turn.config(text=msg, fg="#00FF88" if is_me else "#FF4444")
            messagebox.showinfo("Fim de jogo", msg, parent=self)

        elif t == "resign":
            resigner_id = event["player_id"]
            name = self.player_name if resigner_id == self.player_id else self.opp_name
            self._set_status(f"{name} desistiu.")

    # ── Click handler ────────────────────────────────────────────────────────

    def _on_click(self, row, col):
        if not self.my_turn or self.game_over:
            return

        if self.waiting_capture:
            opp_val = (1 - self.player_id) + 1
            if self.board[row][col] == opp_val:
                self._do_capture(row, col)
            return

        if self.phase == "PLACEMENT":
            self._do_place(row, col)

        elif self.phase == "MOVEMENT":
            my_val = self.player_id + 1
            if self.selected is None:
                if self.board[row][col] == my_val:
                    self.selected = (row, col)
                    self._refresh_board()
            elif self.selected == (row, col):
                self.selected = None
                self._refresh_board()
            else:
                r1, c1 = self.selected
                self._do_move(r1, c1, row, col)

    # ── RPC actions ──────────────────────────────────────────────────────────

    def _do_place(self, row, col):
        self.my_turn = False
        self._update_turn_label()

        def _bg():
            try:
                result = dict(self.proxy.make_move(self.player_id, "place", [row, col]))
            except Exception as e:
                def _err():
                    self.my_turn = True
                    self._update_turn_label()
                    self._set_status(f"Erro de conexão: {e}")
                self.after(0, _err)
                return
            if result["status"] == "ok":
                def _ok():
                    self.board[row][col] = self.player_id + 1
                    self.pieces_placed[self.player_id] += 1
                    self._update_piece_labels()
                    self._refresh_board()
                self.after(0, _ok)
            else:
                def _err():
                    self.my_turn = True
                    self._update_turn_label()
                    self._set_status(result.get("message", "Movimento inválido."))
                self.after(0, _err)

        threading.Thread(target=_bg, daemon=True).start()

    def _do_move(self, r1, c1, r2, c2):
        self.my_turn = False
        self._update_turn_label()

        def _bg():
            try:
                result = dict(self.proxy.make_move(self.player_id, "move", [r1, c1, r2, c2]))
            except Exception as e:
                def _err():
                    self.my_turn = True
                    self._update_turn_label()
                    self._set_status(f"Erro de conexão: {e}")
                self.after(0, _err)
                return
            if result["status"] == "ok":
                def _ok():
                    self.board[r2][c2] = self.board[r1][c1]
                    self.board[r1][c1] = 0
                    self.selected = None
                    self._refresh_board()
                self.after(0, _ok)
            else:
                def _err():
                    self.my_turn = True
                    self._update_turn_label()
                    self._set_status(result.get("message", "Movimento inválido."))
                    self.selected = None
                    self._refresh_board()
                self.after(0, _err)

        threading.Thread(target=_bg, daemon=True).start()

    def _do_capture(self, row, col):
        self.my_turn = False
        self._update_turn_label()

        def _bg():
            try:
                result = dict(self.proxy.make_move(self.player_id, "capture", [row, col]))
            except Exception as e:
                def _err():
                    self.my_turn = True
                    self._update_turn_label()
                    self._set_status(f"Erro de conexão: {e}")
                self.after(0, _err)
                return
            if result["status"] == "ok":
                def _ok():
                    self.board[row][col] = 0
                    self.waiting_capture = False
                    self._update_piece_labels()
                    self._refresh_board()
                self.after(0, _ok)
            else:
                def _err():
                    self.my_turn = True
                    self._update_turn_label()
                    self._set_status(result.get("message", "Captura inválida."))
                self.after(0, _err)

        threading.Thread(target=_bg, daemon=True).start()

    def _resign(self):
        if self.game_over:
            return
        if messagebox.askyesno("Desistir", "Tem certeza que deseja desistir?", parent=self):
            try:
                self.proxy.resign(self.player_id)
                self.game_over = True
            except Exception as e:
                self._set_status(f"Erro: {e}")

    def _send_chat(self):
        text = self.chat_entry.get().strip()
        if not text:
            return
        try:
            self.proxy.send_chat(self.player_id, text)
            self.chat_entry.delete(0, "end")
        except Exception as e:
            self._set_status(f"Erro no chat: {e}")

    # ── UI helpers ───────────────────────────────────────────────────────────

    def _add_chat(self, sender, text):
        self.chat_area.config(state="normal")
        self.chat_area.insert("end", f"[{sender}] {text}\n")
        self.chat_area.see("end")
        self.chat_area.config(state="disabled")

    def _set_status(self, text):
        self.lbl_status.config(text=text)

    def _update_turn_label(self):
        if self.my_turn:
            self.lbl_turn.config(text="Seu turno!", fg="#00FF88")
        else:
            self.lbl_turn.config(text=f"{self.opp_name} está jogando", fg="#FF8888")

    def _update_piece_labels(self):
        opp_id = 1 - self.player_id
        if self.phase == "PLACEMENT":
            my_rem  = game_logic.TOTAL_PIECES - self.pieces_placed[self.player_id]
            opp_rem = game_logic.TOTAL_PIECES - self.pieces_placed[opp_id]
            self.lbl_my_pieces.config(text=f"Suas peças: {my_rem} p/ colocar")
            self.lbl_opp_pieces.config(
                text=f"{self.opp_name}: {opp_rem} p/ colocar")
        else:
            my_cnt  = game_logic.count_pieces(self.board, self.player_id)
            opp_cnt = game_logic.count_pieces(self.board, opp_id)
            self.lbl_my_pieces.config(text=f"Suas peças no tabuleiro: {my_cnt}")
            self.lbl_opp_pieces.config(
                text=f"Peças de {self.opp_name}: {opp_cnt}")

    def _refresh_board(self):
        valid_moves = None
        if (self.selected and self.phase == "MOVEMENT"
                and not self.waiting_capture and self.my_turn):
            r, c = self.selected
            valid_moves = {
                (r + dr, c + dc)
                for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]
                if game_logic.in_bounds(r + dr, c + dc)
                and self.board[r + dr][c + dc] == 0
            }
        self.board_view.draw(
            self.board,
            selected=self.selected,
            valid_moves=valid_moves,
            waiting_capture=self.waiting_capture and self.my_turn,
            my_player_id=self.player_id
        )

    def _on_close(self):
        self.game_over = True
        self.destroy()
