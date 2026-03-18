"""Tests for server.tcp_server.GameServer.

These are integration-style tests that spin up a real TCP server on a
random free port, connect mock clients, exchange messages, and verify
the protocol.
"""

from __future__ import annotations

import asyncio
import json
import unittest


class TestGameServer(unittest.IsolatedAsyncioTestCase):
    """Integration tests for the TCP game server."""

    async def _create_server(self):
        """Create and start a GameServer on a random free port."""
        from server.tcp_server import GameServer

        server = GameServer(host="127.0.0.1", port=0, tick_rate=30)
        # Bind to port 0 so the OS picks a free port
        server._server = await asyncio.start_server(
            server._handle_client, server.host, 0
        )
        port = server._server.sockets[0].getsockname()[1]
        server.port = port
        return server

    async def _connect_client(self, port: int):
        """Open a TCP connection and return (reader, writer)."""
        reader, writer = await asyncio.open_connection("127.0.0.1", port)
        return reader, writer

    async def _read_json(self, reader: asyncio.StreamReader, timeout: float = 2.0):
        """Read one newline-delimited JSON message."""
        data = await asyncio.wait_for(reader.readline(), timeout=timeout)
        return json.loads(data.decode("utf-8").strip())

    async def _send_json(self, writer: asyncio.StreamWriter, msg: dict):
        """Send a newline-delimited JSON message."""
        writer.write((json.dumps(msg) + "\n").encode("utf-8"))
        await writer.drain()

    # ------------------------------------------------------------------
    # Tests
    # ------------------------------------------------------------------

    async def test_client_receives_init_message(self):
        """A connecting client should receive an init message with player_id."""
        server = await self._create_server()
        try:
            reader, writer = await self._connect_client(server.port)
            msg = await self._read_json(reader)
            self.assertEqual(msg["type"], "init")
            self.assertIn(msg["player_id"], [0, 1])
            writer.close()
            await writer.wait_closed()
        finally:
            server._server.close()
            await server._server.wait_closed()

    async def test_two_clients_get_different_ids(self):
        """Two clients should get player_id 0 and 1."""
        server = await self._create_server()
        try:
            r1, w1 = await self._connect_client(server.port)
            msg1 = await self._read_json(r1)

            r2, w2 = await self._connect_client(server.port)
            msg2 = await self._read_json(r2)

            ids = {msg1["player_id"], msg2["player_id"]}
            self.assertEqual(ids, {0, 1})

            w1.close()
            w2.close()
            await w1.wait_closed()
            await w2.wait_closed()
        finally:
            server._server.close()
            await server._server.wait_closed()

    async def test_third_client_rejected(self):
        """A third client should be rejected with an error message."""
        server = await self._create_server()
        try:
            r1, w1 = await self._connect_client(server.port)
            await self._read_json(r1)
            r2, w2 = await self._connect_client(server.port)
            await self._read_json(r2)

            # Third client
            r3, w3 = await self._connect_client(server.port)
            msg3 = await self._read_json(r3)
            self.assertEqual(msg3["type"], "error")

            w1.close()
            w2.close()
            w3.close()
            await w1.wait_closed()
            await w2.wait_closed()
            await w3.wait_closed()
        finally:
            server._server.close()
            await server._server.wait_closed()

    async def test_game_loop_broadcasts_state(self):
        """After two clients connect, the game loop should broadcast state."""
        server = await self._create_server()

        # Start the game loop as a background task
        game_task = asyncio.create_task(server._game_loop())

        try:
            r1, w1 = await self._connect_client(server.port)
            init1 = await self._read_json(r1)

            r2, w2 = await self._connect_client(server.port)
            init2 = await self._read_json(r2)

            # Both clients should receive "start" message
            start1 = await self._read_json(r1)
            start2 = await self._read_json(r2)
            self.assertEqual(start1["type"], "start")
            self.assertEqual(start2["type"], "start")

            # Both clients should receive at least one "state" message
            state1 = await self._read_json(r1)
            self.assertEqual(state1["type"], "state")
            self.assertIn("ball_x", state1["state"])
            self.assertIn("paddle1_y", state1["state"])

            # Stop the game loop
            server._running = False
            await asyncio.sleep(0.1)

            w1.close()
            w2.close()
            await w1.wait_closed()
            await w2.wait_closed()
        finally:
            server._running = False
            game_task.cancel()
            try:
                await game_task
            except asyncio.CancelledError:
                pass
            server._server.close()
            await server._server.wait_closed()

    async def test_server_processes_input(self):
        """Client input should be stored and used by the game loop."""
        server = await self._create_server()
        game_task = asyncio.create_task(server._game_loop())

        try:
            r1, w1 = await self._connect_client(server.port)
            await self._read_json(r1)  # init

            r2, w2 = await self._connect_client(server.port)
            await self._read_json(r2)  # init

            # Wait for start
            await self._read_json(r1)  # start
            await self._read_json(r2)  # start

            # Send input from player 0
            await self._send_json(w1, {"type": "input", "input": {"up": True, "down": False}})

            # Give the server a moment to process
            await asyncio.sleep(0.1)

            # Verify input was stored
            self.assertTrue(server.inputs[0].get("up"))

            server._running = False
            w1.close()
            w2.close()
            await w1.wait_closed()
            await w2.wait_closed()
        finally:
            server._running = False
            game_task.cancel()
            try:
                await game_task
            except asyncio.CancelledError:
                pass
            server._server.close()
            await server._server.wait_closed()


class TestGameServerUnit(unittest.TestCase):
    """Unit tests for GameServer helper methods."""

    def test_next_free_slot_empty(self):
        from server.tcp_server import GameServer
        server = GameServer()
        self.assertEqual(server._next_free_slot(), 0)

    def test_connected_count_empty(self):
        from server.tcp_server import GameServer
        server = GameServer()
        self.assertEqual(server._connected_count(), 0)

    def test_connected_count_with_clients(self):
        from server.tcp_server import GameServer
        server = GameServer()
        # Simulate a connected client by setting a non-None value
        server.clients[0] = "fake_client"
        self.assertEqual(server._connected_count(), 1)
        self.assertEqual(server._next_free_slot(), 1)

    def test_next_free_slot_full(self):
        from server.tcp_server import GameServer
        server = GameServer()
        server.clients[0] = "fake"
        server.clients[1] = "fake"
        self.assertIsNone(server._next_free_slot())


if __name__ == "__main__":
    unittest.main()
