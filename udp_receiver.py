"""
UDP Multicast Receiver — Test Tool

Joins the AIS multicast group and prints received sentences.
Run this in a second window while main.py is running.

Usage:
    python udp_receiver.py
"""

import socket
import struct

MULTICAST_GROUP = "239.192.0.1"
PORT            = 10110


def main():
    # Create UDP socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    # Allow multiple processes to bind to same port
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    # Bind to the port
    sock.bind(('', PORT))

    # Join the multicast group
    group = socket.inet_aton(MULTICAST_GROUP)
    mreq  = struct.pack('4sL', group, socket.INADDR_ANY)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)

    print(f"Joined multicast group {MULTICAST_GROUP}:{PORT}")
    print("Waiting for AIS sentences...")
    print("-" * 50)

    count = 0
    while count < 20:
        data, addr = sock.recvfrom(1024)
        sentence = data.decode('ascii').strip()
        print(f"[{addr[0]}] {sentence}")
        count += 1

    sock.close()
    print("-" * 50)
    print(f"Received {count} sentences.")


if __name__ == "__main__":
    main()