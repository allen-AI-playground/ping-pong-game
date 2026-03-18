"""
Asynchronous TCP game server for 2-player Ping Pong.

Protocol
--------
Every message is a single UTF-8 JSON object terminated by ``\\n``
(newline-delimited JSON).

**Server → Client messages**

* ``{"type": "init", "player_id": <0|1>}``
  Sent once immediately after a client connects.

* ``{"type": "waiting"}``
  Sent periodically while the server is waiting for the second player.

* ``{"type": "start"}``
  Sent to both clients when the game is about to begin.

* ``{"type": "state", "state": { ... }}``
  Broadcast every tick with the latest ``GameState.serialize()`` payload.

* ``{"type": "game_over", "winner": <1|2>}``
  Sent once when the match ends.

**Client → Server messages**

* ``{"type": "input", "input": {"up": <bool>, "down": <bool>}}``
  Sent by the client whenever the player's input changes (or every tick).

Lifecycle
---------
1. Server binds and listens on a TCP port.
2. Exactly 2 clients must connect before the game starts.
3. A fixed-timestep game loop runs at ``TICK_RATE`` Hz.
4. On each tick the server reads the latest inputs, updates the
   ``GameState``, serialises it, and broadcasts to both clients.
5. If a client disconnects, the server stops the game loop and can
   optionally wait for reconnection or shut down.
"""

from __future__ import annotations

import asyncio
import json
import logging
import signal
from typing import Any, Dict, List, Optional, Tuple

from shared.constants import DEFAULT_HOST, DEFAULT_PORT, MAX_PLAYERS, TICK_RATE
from shared.game_state import GameState

logger = logging.getLogger(__name__)


class ClientConnection:
    """Thin wrapper around an asyncio stream pair for one player."""

    __slots__ = ("reader", "writer", "player_id", "addr")

    def __init__(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        player_id: int,
    ) -> None:
        self.reader = reader
        self.writer = writer
        self.player_id = player_id
        self.addr: str = str(writer.get_extra_info("peername"))

    async def send(self, msg: Dict[str, Any]) -> None:
        """Send a JSON message terminated by newline."""
        data = (json.dumps(msg) + "\n").encode("utf-8")
        self.writer.write(data)
        await self.writer.drain()

    async def close(self) -> None:
        """Gracefully close the underlying transport."""
        try:
            self.writer.close()
            await self.writer.wait_closed()
        except Exception:  # pragma: no cover
            pass


class GameServer:
    """TCP server that manages client connections and runs the game loop.

    Parameters
    ----------
    host:
        Address to bind to.
    port:
        TCP port to listen on.
    tick_rate:
        Number of game ticks per second.
    """

    def __init__(
        self,
        host: str = DEFAULT_HOST,
        port: int = DEFAULT_PORT,
        tick_rate: int = TICK_RATE,
    ) -> None:
        self.host = host
        self.port = port
        self.tick_rate = tick_rate
        self.tick_interval: float = 1.0 / tick_rate

        self.game_state = GameState()
        self.clients: List[Optional[ClientConnection]] = [None] * MAX_PLAYERS
        self.inputs: List[Dict[str, Any]] = [{} for _ in range(MAX_PLAYERS)]

        self._running = False
        self._server: Optional[asyncio.AbstractServer] = None
        self._client_tasks: List[asyncio.Task] = []  # type: ignore[type-arg]
        self._game_started = asyncio.Event()
        self._shutdown_event = asyncio.Event()

    # ------------------------------------------------------------------
    # Connection handling
    # ------------------------------------------------------------------

    async def _handle_client(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        """Callback invoked by ``asyncio.start_server`` for every new connection."""

        # Determine the next free player slot
        player_id = self._next_free_slot()
        if player_id is None:
            # Server is full – reject politely
            writer.write(json.dumps({"type": "error", "msg": "Server full"}).encode() + b"\n")
            await writer.drain()
            writer.close()
            await writer.wait_closed()
            return

        client = ClientConnection(reader, writer, player_id)
        self.clients[player_id] = client
        logger.info("Player %d connected from %s", player_id, client.addr)

        # Tell the client which player they are
        await client.send({"type": "init", "player_id": player_id})

        # If we now have all players, signal the game to start
        if self._connected_count() == MAX_PLAYERS:
            logger.info("All %d players connected – starting game", MAX_PLAYERS)
            self._game_started.set()

        # Read input from this client until disconnect
        try:
            await self._read_loop(client)
        except asyncio.CancelledError:
            pass
        except Exception as exc:
            logger.error("Error in client %d read loop: %s", player_id, exc)
        finally:
            logger.info("Player %d disconnected", player_id)
            self.clients[player_id] = None
            self.inputs[player_id] = {}
            await client.close()
            # If a player disconnects during the game, stop the loop
            if self._running:
                logger.info("Player disconnected during game – stopping game loop")
                self._running = False

    async def _read_loop(self, client: ClientConnection) -> None:
        """Continuously read newline-delimited JSON from *client*."""
        while True:
            data = await client.reader.readline()
            if not data:
                # EOF – client disconnected
                break

            try:
                msg = json.loads(data.decode("utf-8").strip())
            except (json.JSONDecodeError, UnicodeDecodeError):
                logger.warning("Malformed message from player %d", client.player_id)
                continue

            if msg.get("type") == "input":
                self.inputs[client.player_id] = msg.get("input", {})

    # ------------------------------------------------------------------
    # Game loop
    # ------------------------------------------------------------------

    async def _game_loop(self) -> None:
        """Fixed-timestep game loop that runs once two players are connected."""

        # Wait until both clients have connected
        logger.info("Waiting for %d players to connect …", MAX_PLAYERS)
        await self._game_started.wait()

        # Notify both clients the game is starting
        await self._broadcast({"type": "start"})

        self._running = True
        logger.info("Game loop running at %d Hz", self.tick_rate)

        loop = asyncio.get_running_loop()

        while self._running:
            tick_start = loop.time()

            # 1. Update game state with latest inputs
            self.game_state.update(self.inputs[0], self.inputs[1])

            # 2. Serialize and broadcast
            state_payload = json.loads(self.game_state.serialize())
            await self._broadcast({"type": "state", "state": state_payload})

            # 3. Check for game over
            if self.game_state.game_over:
                await self._broadcast(
                    {"type": "game_over", "winner": self.game_state.winner}
                )
                logger.info("Game over – Player %d wins!", self.game_state.winner)
                self._running = False
                break

            # 4. Sleep for remainder of tick interval (fixed timestep)
            elapsed = loop.time() - tick_start
            sleep_time = self.tick_interval - elapsed
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)

        logger.info("Game loop stopped")

    # ------------------------------------------------------------------
    # Broadcasting
    # ------------------------------------------------------------------

    async def _broadcast(self, msg: Dict[str, Any]) -> None:
        """Send *msg* to every connected client."""
        for client in self.clients:
            if client is None:
                continue
            try:
                await client.send(msg)
            except Exception as exc:
                logger.error(
                    "Failed to send to player %d: %s", client.player_id, exc
                )
                # Mark for cleanup – the read loop will detect the broken pipe
                self.clients[client.player_id] = None

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _next_free_slot(self) -> Optional[int]:
        for idx, client in enumerate(self.clients):
            if client is None:
                return idx
        return None

    def _connected_count(self) -> int:
        return sum(1 for c in self.clients if c is not None)

    # ------------------------------------------------------------------
    # Server lifecycle
    # ------------------------------------------------------------------

    async def start(self) -> None:
        """Start listening for connections and run the game loop.

        This coroutine runs until the game finishes or the server is
        stopped via :meth:`stop` / ``SIGINT`` / ``SIGTERM``.
        """
        self._server = await asyncio.start_server(
            self._handle_client, self.host, self.port
        )
        addrs = [str(s.getsockname()) for s in self._server.sockets]
        logger.info("TCP server listening on %s", ", ".join(addrs))

        # Install signal handlers for graceful shutdown
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, lambda: asyncio.ensure_future(self.stop()))
            except NotImplementedError:
                # Signal handlers are not available on Windows for
                # SIGTERM; fall back to KeyboardInterrupt handling.
                pass

        try:
            async with self._server:
                await asyncio.gather(
                    self._server.serve_forever(),
                    self._game_loop(),
                )
        except asyncio.CancelledError:
            pass
        finally:
            await self._cleanup()

    async def stop(self) -> None:
        """Signal the server and game loop to shut down."""
        logger.info("Shutting down server …")
        self._running = False
        self._game_started.set()  # unblock if still waiting
        if self._server is not None:
            self._server.close()

    async def _cleanup(self) -> None:
        """Close all client connections."""
        for client in self.clients:
            if client is not None:
                await client.close()
        logger.info("All connections closed")
