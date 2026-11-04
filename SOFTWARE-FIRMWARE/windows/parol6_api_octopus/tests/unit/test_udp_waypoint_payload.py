"""Exercise the actual socket path that offline trajectory previews bypass."""
import socket
import time

from parol6.protocol.wire import MovePCmd, encode_command, decode_command
from parol6.server.transports.udp_transport import UDPTransport


def test_large_waypoint_command_survives_udp_roundtrip():
    waypoints = [[12.125, 108.456, 301.222, i*.123, i*.456, i*.789] for i in range(65)]
    command = MovePCmd(waypoints=waypoints, speed=.7, accel=.7)
    payload = encode_command(command)
    assert len(payload) > 1024
    receiver = UDPTransport('127.0.0.1', 0)
    assert receiver.create_socket()
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
            sender.sendto(payload, receiver.socket.getsockname())
            deadline = time.monotonic() + 2
            received = None
            while received is None and time.monotonic() < deadline:
                received = receiver.poll_receive()
                if received is None:
                    time.sleep(.001)
        assert received is not None
        assert received[0] == payload
        assert decode_command(received[0]) == command
    finally:
        receiver.close_socket()
