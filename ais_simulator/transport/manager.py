"""
Transport Manager

Holds all output transports and broadcasts to all of them.
The simulation loop calls one method — all transports receive it.

This is the single point of contact between the simulation
engine and all output channels.
"""

import logging

logger = logging.getLogger(__name__)


class TransportManager:
    """
    Manages multiple AIS output transports simultaneously.

    Supports any transport with an async broadcast(sentence) method:
    - TCPServerTransport
    - UDPUnicastTransport
    - UDPMulticastTransport

    Usage:
        manager = TransportManager()
        manager.add(tcp_server)
        manager.add(udp_multicast)
        await manager.broadcast("!AIVDM,...\r\n")
    """

    def __init__(self):
        self._transports = []
        self._sentence_count = 0

    def add(self, transport) -> None:
        """
        Register a transport.

        Args:
            transport: Any object with async broadcast(sentence) method.
        """
        self._transports.append(transport)
        logger.info(
            f"Transport added: {type(transport).__name__} "
            f"(total: {len(self._transports)})"
        )
        print(f"[MGR] Transport registered: {type(transport).__name__}")

    def remove(self, transport) -> None:
        """Remove a transport."""
        self._transports.remove(transport)

    async def broadcast(self, sentence: str) -> None:
        """
        Send a sentence to all registered transports.

        Args:
            sentence: Complete NMEA sentence ending with CRLF.
        """
        self._sentence_count += 1
        for transport in self._transports:
            await transport.broadcast(sentence)

    @property
    def transport_count(self) -> int:
        """Number of registered transports."""
        return len(self._transports)

    @property
    def sentence_count(self) -> int:
        """Total sentences broadcast since start."""
        return self._sentence_count

    def status(self) -> str:
        """Return a status string for logging."""
        names = [type(t).__name__ for t in self._transports]
        return (
            f"TransportManager: {len(self._transports)} transports "
            f"[{', '.join(names)}] "
            f"sentences={self._sentence_count}"
        )