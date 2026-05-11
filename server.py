import threading
from xmlrpc.server import SimpleXMLRPCServer
from socketserver import ThreadingMixIn
import game_logic


class ThreadedXMLRPCServer(ThreadingMixIn, SimpleXMLRPCServer):
    daemon_threads = True


class DaraServer:
    def __init__(self):
        self.names = [None, None]
        self.board = [[0] * game_logic.COLS for _ in range(game_logic.ROWS)]
        self.phase = "PLACEMENT"
        self.current_turn = 0
        self.pieces_placed = [0, 0]
        self.waiting_capture = False
        self.game_over = False
        self.event_queues = {0: [], 1: []}
        self.lock = threading.Lock()

    def _push(self, player_id, event):
        self.event_queues[player_id].append(event)

    def _broadcast(self, event):
        self.event_queues[0].append(event)
        self.event_queues[1].append(event)

    def join_game(self, name):
        with self.lock:
            if None not in self.names:
                return {"status": "full"}
            pid = self.names.index(None)
            self.names[pid] = name
            print(f"[Srv] Jogador {pid} conectado: {name}")
            if None not in self.names:
                self._broadcast({"type": "names", "p0": self.names[0], "p1": self.names[1]})
                self._broadcast({"type": "start", "starter": 0})
                self._broadcast({"type": "turn", "player_id": 0})
                print(f"[Srv] Jogo iniciado! {self.names[0]} começa.")
            return {"status": "ok", "player_id": pid}

    def make_move(self, player_id, move_type, data):
        with self.lock:
            if self.game_over:
                return {"status": "error", "message": "jogo encerrado"}
            if player_id != self.current_turn:
                return {"status": "error", "message": "não é seu turno"}

            opp = 1 - player_id
            board_val = player_id + 1

            if move_type == "place":
                if self.phase != "PLACEMENT":
                    return {"status": "error", "message": "fase errada"}
                if self.waiting_capture:
                    return {"status": "error", "message": "captura pendente"}
                row, col = int(data[0]), int(data[1])
                if not game_logic.in_bounds(row, col):
                    return {"status": "error", "message": "fora do tabuleiro"}
                if self.board[row][col] != 0:
                    return {"status": "error", "message": "célula ocupada"}
                self.board[row][col] = board_val
                if game_logic.makes_line3(self.board, row, col, player_id):
                    self.board[row][col] = 0
                    return {"status": "error", "message": "formaria linha de 3"}
                self.pieces_placed[player_id] += 1
                self._push(opp, {"type": "place", "row": row, "col": col, "player_id": player_id})
                print(f"[Srv] P{player_id} colocou em ({row},{col})")
                if game_logic.all_placed(self.pieces_placed):
                    self.phase = "MOVEMENT"
                    self.current_turn = opp
                    self._broadcast({"type": "phase", "phase": "MOVEMENT"})
                    self._broadcast({"type": "turn", "player_id": self.current_turn})
                    print("[Srv] Fase de movimentação iniciada!")
                else:
                    self.current_turn = opp
                    self._broadcast({"type": "turn", "player_id": self.current_turn})
                return {"status": "ok"}

            elif move_type == "move":
                if self.phase != "MOVEMENT":
                    return {"status": "error", "message": "fase errada"}
                if self.waiting_capture:
                    return {"status": "error", "message": "captura pendente"}
                r1, c1, r2, c2 = int(data[0]), int(data[1]), int(data[2]), int(data[3])
                if self.board[r1][c1] != board_val:
                    return {"status": "error", "message": "peça inválida"}
                if self.board[r2][c2] != 0:
                    return {"status": "error", "message": "destino ocupado"}
                if not game_logic.is_adjacent(r1, c1, r2, c2):
                    return {"status": "error", "message": "movimento inválido"}
                self.board[r2][c2] = board_val
                self.board[r1][c1] = 0
                self._push(opp, {"type": "move", "r1": r1, "c1": c1, "r2": r2, "c2": c2,
                                  "player_id": player_id})
                print(f"[Srv] P{player_id} moveu ({r1},{c1})->({r2},{c2})")
                if game_logic.makes_line3(self.board, r2, c2, player_id):
                    self.waiting_capture = True
                    self._broadcast({"type": "line3", "player_id": player_id})
                    print(f"[Srv] P{player_id} formou linha de 3!")
                else:
                    self.current_turn = opp
                    self._broadcast({"type": "turn", "player_id": self.current_turn})
                return {"status": "ok"}

            elif move_type == "capture":
                if not self.waiting_capture:
                    return {"status": "error", "message": "sem captura pendente"}
                opp_val = opp + 1
                row, col = int(data[0]), int(data[1])
                if self.board[row][col] != opp_val:
                    return {"status": "error", "message": "não é peça do oponente"}
                self.board[row][col] = 0
                self.waiting_capture = False
                self._broadcast({"type": "capture", "row": row, "col": col})
                print(f"[Srv] P{player_id} capturou em ({row},{col})")
                opp_count = game_logic.count_pieces(self.board, opp)
                if opp_count <= 2:
                    self.game_over = True
                    self._broadcast({"type": "winner", "player_id": player_id,
                                     "name": self.names[player_id]})
                    print(f"[Srv] Vencedor: {self.names[player_id]}")
                else:
                    self.current_turn = opp
                    self._broadcast({"type": "turn", "player_id": self.current_turn})
                return {"status": "ok"}

            return {"status": "error", "message": "tipo desconhecido"}

    def get_events(self, player_id):
        with self.lock:
            events = list(self.event_queues[player_id])
            self.event_queues[player_id].clear()
            return events

    def send_chat(self, player_id, text):
        with self.lock:
            sender = self.names[player_id] or f"Jogador {player_id}"
            self._broadcast({"type": "chat", "sender": sender, "text": text})
        return True

    def resign(self, player_id):
        with self.lock:
            if self.game_over:
                return False
            self.game_over = True
            opp = 1 - player_id
            self._broadcast({"type": "resign", "player_id": player_id})
            self._broadcast({"type": "winner", "player_id": opp,
                              "name": self.names[opp]})
            print(f"[Srv] {self.names[player_id]} desistiu.")
        return True


def main():
    print("=" * 50)
    print("  Servidor DARA-RMI  (XML-RPC)")
    print("  Porta: 9090")
    print("=" * 50)
    server = ThreadedXMLRPCServer(
        ("0.0.0.0", 9090),
        allow_none=True,
        logRequests=False
    )
    server.register_instance(DaraServer())
    print("Aguardando jogadores...\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[Srv] Servidor encerrado.")


if __name__ == "__main__":
    main()
