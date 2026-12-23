"""Vox's App Server client against a small server on a Unix socket: what it passes on, and not."""

import contextlib
import json
import socket
import struct
import threading

from vox.appserver import AppServer


def read_frame(conn: socket.socket) -> dict:
    """One masked text frame from the client, as a client must send it."""
    _, second = conn.recv(2, socket.MSG_WAITALL)
    size = second & 0x7F
    if size == 126:
        size = struct.unpack("!H", conn.recv(2, socket.MSG_WAITALL))[0]
    mask = conn.recv(4, socket.MSG_WAITALL)
    payload = conn.recv(size, socket.MSG_WAITALL)
    return json.loads(bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))


def send_frame(conn: socket.socket, message: dict) -> None:
    payload = json.dumps(message).encode()
    header = struct.pack("!BB", 0x81, len(payload)) if len(payload) < 126 else (
        struct.pack("!BBH", 0x81, 126, len(payload)))  # fmt: skip
    conn.sendall(header + payload)


def serve(listener: socket.socket, received: list) -> None:
    """Answers the handshake and `initialize`; around its answer to `thread/resume`, it sends a
    notification and a request of its own; after it, one more notification."""
    conn, _ = listener.accept()
    with conn:
        request = b""
        while b"\r\n\r\n" not in request:
            request += conn.recv(1024)
        conn.sendall(b"HTTP/1.1 101 Switching Protocols\r\n\r\n")
        send_frame(conn, {"id": read_frame(conn)["id"], "result": {}})  # initialize
        received.append(read_frame(conn))  # initialized
        resume = read_frame(conn)
        received.append(resume)
        send_frame(conn, {"method": "thread/realtime/transcript/delta", "params": {"n": 1}})
        send_frame(conn, {"id": 0, "method": "item/tool/requestUserInput", "params": {}})
        send_frame(conn, {"id": resume["id"], "result": {"resumed": True}})
        send_frame(conn, {"method": "thread/realtime/transcript/delta", "params": {"n": 2}})
        conn.settimeout(2)
        # Nothing more comes from the client: it never answers the server's request.
        with contextlib.suppress(TimeoutError, ValueError):
            received.append(read_frame(conn))


def test_notifications_reach_the_handler_and_the_server_s_requests_go_unanswered(short_tmp):
    path = short_tmp / "app-server.sock"
    listener = socket.socket(socket.AF_UNIX)
    listener.bind(str(path))
    listener.listen(1)
    received: list = []
    server = threading.Thread(target=serve, args=(listener, received))
    server.start()
    heard = []
    with AppServer(path) as client:
        client.on_notification = heard.append
        assert client.call("thread/resume", {"threadId": "t1"}) == {"resumed": True}
        client.pump(0.5)
    server.join()
    listener.close()
    assert [m["params"]["n"] for m in heard] == [1, 2]
    assert [m.get("method") for m in received] == ["initialized", "thread/resume"]
