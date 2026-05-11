# DARA-RMI — Jogo Dara via XML-RPC

Projeto 2 da disciplina de Programação Paralela e Distribuída (IFCE 2026.1).  
Migração do jogo Dara (Projeto 1, sockets TCP) para comunicação via RPC, utilizando o módulo `xmlrpc` do Python.

---

## Visão geral

O jogo Dara é um jogo de tabuleiro para dois jogadores originário da Nigéria. Esta implementação distribui o jogo em rede: um processo servidor centraliza o estado da partida e dois clientes se conectam remotamente, cada um exibindo sua própria interface gráfica.

A comunicação entre cliente e servidor é feita exclusivamente via chamadas de procedimento remoto (XML-RPC), substituindo os sockets TCP utilizados no Projeto 1.

---

## Arquitetura

```
┌──────────────────────────────────────────────┐
│           server.py  (porta 9090)            │
│   ThreadedXMLRPCServer + classe DaraServer   │
│                                              │
│   Estado compartilhado:                      │
│     board[5][6], phase, current_turn,        │
│     pieces_placed, waiting_capture,          │
│     event_queues{0:[], 1:[]}                 │
└─────────────┬────────────────┬───────────────┘
              │  XML-RPC/HTTP  │  XML-RPC/HTTP
       ┌──────▼──────┐  ┌──────▼──────┐
       │  Jogador 0  │  │  Jogador 1  │
       │  client.py  │  │  client.py  │
       │ UI/game_win │  │ UI/game_win │
       │ UI/board_vi │  │ UI/board_vi │
       └─────────────┘  └─────────────┘
```

O servidor é a única fonte de verdade. Os clientes nunca se comunicam entre si — toda troca passa pelo servidor. Cada cliente mantém uma cópia local do tabuleiro, atualizada por eventos recebidos via polling a cada 50 ms.

---

## Estrutura de arquivos

| Arquivo | Responsabilidade |
|---|---|
| `server.py` | Servidor XML-RPC, estado da partida, validação das regras |
| `game_logic.py` | Lógica pura do jogo (sem rede, sem UI) |
| `client.py` | Ponto de entrada do cliente, diálogo de conexão |
| `UI/game_window.py` | Janela principal do jogo, polling, tratamento de eventos |
| `UI/board_view.py` | Canvas Tkinter do tabuleiro, renderização de peças |

---

## Interface RPC (métodos expostos pelo servidor)

Todos os métodos são chamados pelo cliente via `xmlrpc.client.ServerProxy`.

### `join_game(name: str) -> dict`

Registra um jogador na partida.

```
Retorno:
  {"status": "ok",   "player_id": 0}   # primeiro jogador
  {"status": "ok",   "player_id": 1}   # segundo jogador
  {"status": "full"}                   # sala já com 2 jogadores
```

Quando o segundo jogador entra, o servidor coloca automaticamente nas filas de ambos os eventos `names`, `start` e `turn`, iniciando a partida.

---

### `make_move(player_id: int, move_type: str, data: list) -> dict`

Executa uma ação do jogador. Valida turno, fase e regras antes de aplicar.

**`move_type = "place"` — fase de colocação**
```
data: [row, col]
Retorno: {"status": "ok"} | {"status": "error", "message": "..."}
```
Rejeita se: fora do tabuleiro, célula ocupada, formaria linha de 3.

**`move_type = "move"` — fase de movimentação**
```
data: [r1, c1, r2, c2]
Retorno: {"status": "ok"} | {"status": "error", "message": "..."}
```
Rejeita se: peça não pertence ao jogador, destino ocupado, não é célula adjacente.  
Se o movimento formar linha de 3, ativa captura obrigatória (não passa o turno).

**`move_type = "capture"` — captura de peça do oponente**
```
data: [row, col]
Retorno: {"status": "ok"} | {"status": "error", "message": "..."}
```
Só é válido enquanto `waiting_capture = True` (após linha de 3).  
Remove a peça do oponente na célula indicada.  
Se o oponente ficar com ≤2 peças, encerra a partida.

---

### `get_events(player_id: int) -> list`

Retorna e esvazia a fila de eventos do jogador. Chamado pelo cliente a cada 50 ms (polling).

```
Retorno: lista de dicts (pode ser vazia)
```

---

### `send_chat(player_id: int, text: str) -> bool`

Envia mensagem de chat. O servidor coloca o evento `chat` nas filas de ambos os jogadores.

---

### `resign(player_id: int) -> bool`

Registra desistência. Coloca eventos `resign` e `winner` (oponente como vencedor) nas filas de ambos.

---

## Sistema de eventos

O servidor se comunica com os clientes por meio de um sistema de filas de eventos. Cada jogador tem sua própria fila (`event_queues[0]` e `event_queues[1]`). O cliente consome esses eventos via polling e os processa na thread principal do Tkinter.

| Tipo | Campos | Destinatários |
|------|--------|---------------|
| `names` | `p0`, `p1` | ambos |
| `start` | `starter` (int) | ambos |
| `turn` | `player_id` | ambos |
| `phase` | `phase` ("MOVEMENT") | ambos |
| `place` | `row`, `col`, `player_id` | oponente |
| `move` | `r1`, `c1`, `r2`, `c2`, `player_id` | oponente |
| `line3` | `player_id` | ambos |
| `capture` | `row`, `col` | ambos |
| `chat` | `sender`, `text` | ambos |
| `winner` | `player_id`, `name` | ambos |
| `resign` | `player_id` | ambos |

---

## Regras do jogo Dara

- **Tabuleiro:** 5 linhas × 6 colunas
- **Peças por jogador:** 12
- **Jogador que inicia:** Jogador 1 (player_id = 0)

### Fase de Colocação

Jogadores se alternam colocando uma peça por turno nas intersecções do tabuleiro.  
**Regra:** É proibido formar linha de 3 peças próprias (horizontal ou vertical) durante a colocação.  
A fase termina quando ambos os jogadores colocaram todas as 12 peças.

### Fase de Movimentação

Cada jogador move uma de suas peças para uma célula adjacente vazia (acima, abaixo, esquerda ou direita — sem diagonais).  
**Regra:** Se o movimento formar uma linha de 3 peças próprias, o jogador deve imediatamente capturar uma peça do oponente (qualquer peça, à sua escolha). O turno só passa ao oponente após a captura.

### Vitória

O jogo termina quando um jogador ficar com 2 ou menos peças no tabuleiro. O outro jogador é declarado vencedor.

---

## Como executar

### Requisitos

- Python 3.8 ou superior (sem dependências externas — apenas biblioteca padrão)

### 1. Iniciar o servidor

```bash
python server.py
```

O servidor aguarda conexões na porta 9090. Mantenha o terminal aberto durante toda a partida.

### 2. Conectar os jogadores

Em dois terminais diferentes (ou em máquinas diferentes):

```bash
python client.py
```

Preencha os campos na janela de conexão:
- **Host:** endereço IP do servidor (use `localhost` se estiver na mesma máquina)
- **Porta:** 9090 (padrão)
- **Nome:** nome do jogador

O segundo jogador a conectar inicia a partida automaticamente.

---

## Decisões de implementação

**Thread safety no servidor:** Todo acesso ao estado da partida passa por um `threading.Lock`, pois o `ThreadedXMLRPCServer` atende as requisições dos dois clientes em threads simultâneas.

**Dois proxies no cliente:** `xmlrpc.client.ServerProxy` não é thread-safe (reutiliza uma única conexão HTTP internamente). O cliente usa dois proxies distintos: `self.proxy` para ações do jogador (thread principal) e `self.poll_proxy` para polling de eventos (thread de background), evitando a exceção `CannotSendRequest`.

**Ações em threads de background:** As chamadas `make_move` são executadas em threads separadas para não bloquear a interface gráfica enquanto aguardam resposta do servidor. As atualizações de UI são agendadas de volta para a thread principal via `self.after(0, callback)`.
