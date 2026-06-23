"""
AIS UDP Transport

Supports two modes:
1. Unicast  — sends to one specific host:port
2. Multicast — sends to multicast group, received by all members

Standard AIS multicast group: 239.192.0.1:10110
"""

import socket
import logging

logger = logging.getLogger(__name__)

# Standard AIS multicast group (IALA recommendation)
AIS_MULTICAST_GROUP = "239.192.0.1"
AIS_MULTICAST_PORT  = 10110
AIS_MULTICAST_TTL   = 32   # hops — 32 = site-local scope


class UDPUnicastTransport:
    """
    Sends AIS NMEA sentences to one specific host and port via UDP.

    Use when you know the exact address of the receiving system.
    No connection setup needed — just send and forget.

    Usage:
        udp = UDPUnicastTransport(host='192.168.1.50', port=10110)
        udp.start()
        await udp.broadcast("!AIVDM,...\r\n")
        udp.stop()
    """

    def __init__(self, host: str, port: int = 10110):
        """
        Args:
            host: Target IP address or hostname.
            port: Target UDP port (default 10110).
        """
        self.host   = host
        self.port   = port
        self._sock  = None

    def start(self) -> None:
        """Create the UDP socket."""
        self._sock = socket.socket(
            socket.AF_INET,      # IPv4
            socket.SOCK_DGRAM    # UDP
        )
        logger.info(f"UDP unicast transport ready → {self.host}:{self.port}")
        print(f"[UDP] Unicast ready → {self.host}:{self.port}")

    def stop(self) -> None:
        """Close the UDP socket."""
        if self._sock:
            self._sock.close()
            self._sock = None
        print(f"[UDP] Unicast stopped.")

    async def broadcast(self, sentence: str) -> None:
        """
        Send one NMEA sentence to the target host.

        Args:
            sentence: Complete NMEA sentence ending with CRLF.
        """
        if not self._sock:
            return
        try:
            data = sentence.encode('ascii')
            self._sock.sendto(data, (self.host, self.port))
        except Exception as e:
            logger.error(f"UDP unicast send error: {e}")


class UDPMulticastTransport:
    """
    Sends AIS NMEA sentences to a UDP multicast group.

    All devices on the local network that have joined the group
    receive the sentences automatically. No per-client configuration.

    Standard AIS multicast: 239.192.0.1:10110

    Usage:
        udp = UDPMulticastTransport()
        udp.start()
        await udp.broadcast("!AIVDM,...\r\n")
        udp.stop()
    """

    def __init__(self,
                 group: str = AIS_MULTICAST_GROUP,
                 port:  int = AIS_MULTICAST_PORT,
                 ttl:   int = AIS_MULTICAST_TTL):
        """
        Args:
            group: Multicast group IP (default: 239.192.0.1).
            port:  UDP port (default: 10110).
            ttl:   Time-to-live / hop limit (default: 32).
                   Controls how far the multicast packet travels:
                   1  = same subnet only
                   32 = site-local (same building/campus)
                   255= global (not recommended for AIS)
        """
        self.group  = group
        self.port   = port
        self.ttl    = ttl
        self._sock  = None

    def start(self) -> None:
        """
        Create and configure the multicast UDP socket.

        Key socket options:
        IP_MULTICAST_TTL  — sets the hop limit
        IP_MULTICAST_LOOP — enables loopback so the sender
                           can also receive its own multicast
                           (useful for testing on one machine)
        """
        self._sock = socket.socket(
            socket.AF_INET,
            socket.SOCK_DGRAM
        )

        # Allow multiple processes to bind to this port
        self._sock.setsockopt(
            socket.SOL_SOCKET,
            socket.SO_REUSEADDR,
            1
        )

        # Set multicast TTL (hop limit)
        self._sock.setsockopt(
            socket.IPPROTO_IP,
            socket.IP_MULTICAST_TTL,
            self.ttl
        )

        # Enable loopback — sender can receive its own multicast
        # Useful for testing: run sender and receiver on same PC
        self._sock.setsockopt(
            socket.IPPROTO_IP,
            socket.IP_MULTICAST_LOOP,
            1
        )

        logger.info(
            f"UDP multicast transport ready → "
            f"{self.group}:{self.port} TTL={self.ttl}"
        )
        print(f"[UDP] Multicast ready → {self.group}:{self.port}")

    def stop(self) -> None:
        """Close the multicast socket."""
        if self._sock:
            self._sock.close()
            self._sock = None
        print("[UDP] Multicast stopped.")

    async def broadcast(self, sentence: str) -> None:
        """
        Send one NMEA sentence to the multicast group.

        Sent once — received by all group members simultaneously.

        Args:
            sentence: Complete NMEA sentence ending with CRLF.
        """
        if not self._sock:
            return
        try:
            data = sentence.encode('ascii')
            self._sock.sendto(data, (self.group, self.port))
        except Exception as e:
            logger.error(f"UDP multicast send error: {e}")