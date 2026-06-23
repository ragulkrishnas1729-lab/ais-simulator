"""
AIS TCP Server Transport

Listens on TCP port 10110 (IANA registered for NMEA 0183).
Accepts multiple simultaneous client connections.
Broadcasts NMEA sentences to all connected clients.
Uses per-client queues so a slow client never blocks the simulator.
"""

import asyncio
import logging

logger = logging.getLogger(__name__)


class TCPServerTransport:
    """
    Async TCP server that broadcasts NMEA sentences to all clients.

    Usage:
        server = TCPServerTransport(host='0.0.0.0', port=10110)
        await server.start()
        await server.broadcast("!AIVDM,...\r\n")
        await server.stop()
    """

    def __init__(self, host: str = '0.0.0.0', port: int = 10110,
                 max_queue_size: int = 100):
        """
        Args:
            host:           IP to listen on. '0.0.0.0' = all interfaces.
            port:           TCP port. 10110 is NMEA standard.
            max_queue_size: Max sentences queued per client.
                           Oldest dropped when full.
        """
        self.host           = host
        self.port           = port
        self.max_queue_size = max_queue_size

        # Dict of {client_id: asyncio.Queue}
        # Each connected client gets its own send queue
        self._clients: dict[str, asyncio.Queue] = {}

        self._server = None   # asyncio server object

    async def start(self) -> None:
        """Start listening for client connections."""
        self._server = await asyncio.start_server(
            self._handle_client,
            self.host,
            self.port
        )
        addr = self._server.sockets[0].getsockname()
        logger.info(f"AIS TCP server listening on {addr[0]}:{addr[1]}")
        print(f"[TCP] Listening on {addr[0]}:{addr[1]}")

    async def stop(self) -> None:
        """Stop the server and close all client connections."""
        if self._server:
            self._server.close()
            await self._server.wait_closed()
            logger.info("AIS TCP server stopped.")
            print("[TCP] Server stopped.")

    async def broadcast(self, sentence: str) -> None:
        """
        Send a NMEA sentence to all connected clients.

        Puts the sentence into each client's queue.
        If a client's queue is full, the oldest sentence is dropped.
        This method never blocks — it returns immediately.

        Args:
            sentence: Complete NMEA sentence ending with CRLF.
        """
        disconnected = []

        for client_id, queue in self._clients.items():
            if queue.full():
                # Drop oldest sentence to make room — slow client
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            try:
                queue.put_nowait(sentence)
            except Exception:
                disconnected.append(client_id)

        # Clean up any clients that errored
        for client_id in disconnected:
            self._clients.pop(client_id, None)

    @property
    def client_count(self) -> int:
        """Number of currently connected clients."""
        return len(self._clients)

    async def _handle_client(self, reader: asyncio.StreamReader,
                             writer: asyncio.StreamWriter) -> None:
        """
        Called automatically by asyncio when a client connects.
        Creates a queue for the client and starts sending sentences.
        """
        addr = writer.get_extra_info('peername')
        client_id = f"{addr[0]}:{addr[1]}"

        # Create this client's send queue
        queue = asyncio.Queue(maxsize=self.max_queue_size)
        self._clients[client_id] = queue

        print(f"[TCP] Client connected: {client_id} "
              f"(total: {self.client_count})")
        logger.info(f"Client connected: {client_id}")

        try:
            # Keep sending sentences from this client's queue
            while True:
                sentence = await queue.get()

                # Check if client is still connected
                if writer.is_closing():
                    break

                writer.write(sentence.encode('ascii'))
                await writer.drain()   # wait for data to be sent

        except (ConnectionResetError, BrokenPipeError, asyncio.CancelledError):
            # Client disconnected — normal, not an error
            pass
        except Exception as e:
            logger.error(f"Error with client {client_id}: {e}")
        finally:
            # Clean up this client
            self._clients.pop(client_id, None)
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
            print(f"[TCP] Client disconnected: {client_id} "
                  f"(total: {self.client_count})")
            logger.info(f"Client disconnected: {client_id}")