# Ping Pong Game

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A Python Ping Pong game that allows two users to play it over a TCP connection.

## 🏗 Architecture & Workflows

### System Architecture

The game uses a Client-Server architecture where the server maintains the authoritative game state and broadcasts it to both clients.

```mermaid
graph TD
    subgraph Server
        S[Game Server]
        GS[Game State Manager]
        S <--> GS
    end

    subgraph Client 1
        C1[Player 1 Client]
        UI1[Pygame UI]
        C1 <--> UI1
    end

    subgraph Client 2
        C2[Player 2 Client]
        UI2[Pygame UI]
        C2 <--> UI2
    end

    C1 <-->|TCP: Input/State| S
    C2 <-->|TCP: Input/State| S
```

### Game Communication Workflow

```mermaid
sequenceDiagram
    participant P1 as Player 1 Client
    participant S as Game Server
    participant P2 as Player 2 Client

    Note over S: Server starts and waits for connections
    P1->>S: Connect
    S-->>P1: Connection accepted (Player 1)
    
    P2->>S: Connect
    S-->>P2: Connection accepted (Player 2)
    
    Note over S: Game Starts
    
    loop Game Loop (60 FPS)
        P1->>S: Send Player 1 Input (Up/Down)
        P2->>S: Send Player 2 Input (Up/Down)
        
        Note over S: Update Game State<br/>(Paddles, Ball, Score)
        
        S-->>P1: Broadcast Game State
        S-->>P2: Broadcast Game State
        
        Note over P1,P2: Render updated state
    end
```

## 📁 File Structure

```text
ping-pong-game/
├── README.md           # Project documentation
├── requirements.txt    # Python dependencies
├── server/
│   ├── __init__.py
│   └── server.py       # Game server logic and state management
└── client/
    ├── __init__.py
    ├── client.py       # Game client logic and network communication
    └── ui.py           # Pygame rendering and input handling
```

## 🚀 Setup and Execution Instructions

### Prerequisites

- Python 3.8 or higher
- `pygame` library

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/allen-AI-playground/ping-pong-game.git
   cd ping-pong-game
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   *(Or just `pip install pygame` if `requirements.txt` is not yet available)*

### Running the Game

The game requires one server instance and two client instances to be running.

**1. Start the Server**
Open a terminal and run:
```bash
python server/server.py
```
*The server will start listening for incoming connections.*

**2. Start Player 1 Client**
Open a second terminal and run:
```bash
python client/client.py
```

**3. Start Player 2 Client**
Open a third terminal and run:
```bash
python client/client.py
```

*Once both clients are connected, the game will start automatically!*

## 🎮 Controls

- **Player 1 (Left Side):** `W` (Up) / `S` (Down)
- **Player 2 (Right Side):** `Up Arrow` / `Down Arrow`
*(Note: Controls might vary depending on client implementation)*
