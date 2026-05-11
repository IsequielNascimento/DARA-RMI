import tkinter as tk
from tkinter import messagebox
import xmlrpc.client
from UI.game_window import GameWindow

CLR_BG     = "#0D0D1A"
CLR_PANEL  = "#12122A"
CLR_ACCENT = "#5555FF"
CLR_TEXT   = "#CCCCEE"


class ConnectDialog(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("DARA-RMI — Conectar")
        self.configure(bg=CLR_BG)
        self.resizable(False, False)
        self._build_ui()

    def _build_ui(self):
        frame = tk.Frame(self, bg=CLR_PANEL, relief="solid", bd=1)
        frame.pack(padx=30, pady=30)

        tk.Frame(frame, bg=CLR_ACCENT, height=3).pack(fill="x")

        inner = tk.Frame(frame, bg=CLR_PANEL, padx=20, pady=20)
        inner.pack()

        tk.Label(inner, text="DARA-RMI", bg=CLR_PANEL, fg=CLR_ACCENT,
                 font=("Arial", 20, "bold")).pack(pady=(0, 4))
        tk.Label(inner, text="Jogo Dara via XML-RPC", bg=CLR_PANEL, fg=CLR_TEXT,
                 font=("Arial", 11)).pack(pady=(0, 20))

        def row(label, default):
            f = tk.Frame(inner, bg=CLR_PANEL)
            f.pack(fill="x", pady=4)
            tk.Label(f, text=label, bg=CLR_PANEL, fg=CLR_TEXT,
                     font=("Arial", 11), width=8, anchor="w").pack(side="left")
            e = tk.Entry(f, bg="#1E1E3A", fg=CLR_TEXT, insertbackground=CLR_TEXT,
                         relief="solid", bd=1, font=("Arial", 11), width=20)
            e.insert(0, default)
            e.pack(side="left")
            return e

        self.ent_host = row("Host:", "localhost")
        self.ent_port = row("Porta:", "9090")
        self.ent_name = row("Nome:", "")
        self.ent_name.focus()

        tk.Button(inner, text="Conectar", command=self._connect,
                  bg=CLR_ACCENT, fg="white", font=("Arial", 12, "bold"),
                  relief="flat", padx=16, pady=6, cursor="hand2").pack(pady=(16, 0))

        self.bind("<Return>", lambda _: self._connect())

    def _connect(self):
        host = self.ent_host.get().strip()
        name = self.ent_name.get().strip()
        try:
            port = int(self.ent_port.get().strip())
        except ValueError:
            messagebox.showerror("Erro", "Porta inválida.", parent=self)
            return

        if not name:
            messagebox.showerror("Erro", "Digite seu nome.", parent=self)
            return

        url = f"http://{host}:{port}"
        try:
            proxy = xmlrpc.client.ServerProxy(url, allow_none=True)
            result = dict(proxy.join_game(name))
        except Exception as e:
            messagebox.showerror("Erro de conexão",
                                 f"Não foi possível conectar ao servidor.\n{e}", parent=self)
            return

        if result.get("status") == "full":
            messagebox.showerror("Sala cheia",
                                 "A sala já está com 2 jogadores.", parent=self)
            return

        player_id = int(result["player_id"])
        self.withdraw()
        GameWindow(self, proxy, url, player_id, name)
        self.mainloop()


if __name__ == "__main__":
    ConnectDialog().mainloop()
