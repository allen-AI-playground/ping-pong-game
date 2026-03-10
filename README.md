# ping-pong-game
A python ping pong game allow two user to play it over tcp connection

## Installation

1. Clone the repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Project Structure

- `client/`: Client-side code (rendering, user input)
- `server/`: Server-side code (game state, logic, network broadcasting)
- `shared/`: Shared code between client and server (constants, network message models)

## Running

Start the server:
```bash
python -m server.main
```

Start a client:
```bash
python -m client.main
```
