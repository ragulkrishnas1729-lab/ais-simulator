import pytest
import asyncio
import socket
import struct
from ais_simulator.transport.udp_transport import (
    UDPUnicastTransport,
    UDPMulticastTransport,
    AIS_MULTICAST_GROUP,
    AIS_MULTICAST_PORT
)
from ais_simulator.transport.manager import TransportManager


# ── Unicast tests ─────────────────────────────────────────────────

def test_unicast_start_stop():
    """Transport starts and stops without error."""
    udp = UDPUnicastTransport(host='127.0.0.1', port=10111)
    udp.start()
    assert udp._sock is not None
    udp.stop()
    assert udp._sock is None


def test_unicast_sends_sentence():
    """
    Unicast transport sends a sentence that can be received
    on the same machine via a listening socket.
    """
    PORT = 10112

    # Create a receiving socket first
    receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    receiver.bind(('127.0.0.1', PORT))
    receiver.settimeout(2.0)

    # Send via transport
    udp = UDPUnicastTransport(host='127.0.0.1', port=PORT)
    udp.start()

    sentence = "!AIVDM,1,1,,A,test,0*00\r\n"
    asyncio.run(udp.broadcast(sentence))

    # Receive and verify
    data, _ = receiver.recvfrom(1024)
    assert data.decode('ascii') == sentence

    udp.stop()
    receiver.close()


# ── Multicast tests ───────────────────────────────────────────────

def test_multicast_start_stop():
    """Multicast transport starts and stops without error."""
    udp = UDPMulticastTransport()
    udp.start()
    assert udp._sock is not None
    udp.stop()
    assert udp._sock is None


def test_multicast_sends_sentence():
    """
    Multicast transport sends a sentence that can be received
    by joining the multicast group.
    """
    GROUP = AIS_MULTICAST_GROUP
    PORT  = 10113

    # Create multicast receiver
    receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    receiver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    receiver.bind(('', PORT))

    # Join multicast group
    mreq = struct.pack(
        '4sL', socket.inet_aton(GROUP), socket.INADDR_ANY
    )
    receiver.setsockopt(
        socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq
    )
    receiver.settimeout(2.0)

    # Send via multicast transport
    udp = UDPMulticastTransport(group=GROUP, port=PORT)
    udp.start()

    sentence = "!AIVDM,1,1,,A,test,0*00\r\n"
    asyncio.run(udp.broadcast(sentence))

    # Receive and verify
    data, _ = receiver.recvfrom(1024)
    assert data.decode('ascii') == sentence

    udp.stop()
    receiver.close()


# ── Transport Manager tests ───────────────────────────────────────

def test_manager_adds_transports():
    """Manager correctly counts registered transports."""
    manager = TransportManager()
    udp1 = UDPUnicastTransport('127.0.0.1', 10114)
    udp2 = UDPUnicastTransport('127.0.0.1', 10115)
    manager.add(udp1)
    manager.add(udp2)
    assert manager.transport_count == 2


def test_manager_counts_sentences():
    """Manager correctly counts broadcast sentences."""
    manager = TransportManager()

    class FakeTransport:
        async def broadcast(self, sentence):
            pass

    manager.add(FakeTransport())
    asyncio.run(manager.broadcast("test1\r\n"))
    asyncio.run(manager.broadcast("test2\r\n"))
    assert manager.sentence_count == 2


def test_manager_status_string():
    """Status string contains transport name and count."""
    manager = TransportManager()
    udp = UDPUnicastTransport('127.0.0.1', 10116)
    manager.add(udp)
    status = manager.status()
    assert "UDPUnicastTransport" in status
    assert "1" in status