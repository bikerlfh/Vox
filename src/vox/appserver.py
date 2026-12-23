"""The smallest client of Codex's App Server that the watcher needs to hear a call and speak in it.

JSON-RPC over a WebSocket on the Unix socket `vox start` gives the App Server (VoxRelay
`appserver.py`, without its allow-lists, backlog and notification filters). Notifications go to
`on_notification`; requests from the server are skipped: Vox answers none, so it can approve
nothing. Approval requests reach only connections that can approve; other requests of a thread
reach every connection attached to it, and stay open for the TUI when Vox does not answer or
disconnects (Codex 0.175.0 source, `outgoing_message.rs`).
"""

from __future__ import annotations

import base64
import json
import os
import select
import socket
import struct
import time
from collections.abc import Callable
from pathlib import Path

TIMEOUT_SECONDS = 5
CLOSE, PING, PONG = 0x8, 0x9, 0xA


class RequestError(RuntimeError):
    """The App Server answered a call with an error."""


class AppServer:
    """One connection. Realtime methods are experimental: it asks for them at `initialize`."""

    def __init__(self, path: Path):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(TIMEOUT_SECONDS)
        self.buffer = b""
        self.last_id = 0
        self.on_notification: Callable[[dict], None] | None = None
        try:
            self.sock.connect(str(path))
            self.handshake()
            client = {"name": "vox", "title": "Vox", "version": "0.1.0"}
            self.call(
                "initialize", {"clientInfo": client, "capabilities": {"experimentalApi": True}}
            )
            self.send({"method": "initialized"})
        except BaseException:
            self.sock.close()
            raise

    def __enter__(self) -> AppServer:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def close(self) -> None:
        self.sock.close()

    def call(self, method: str, params: dict) -> dict:
        self.last_id += 1
        self.send({"id": self.last_id, "method": method, "params": params})
        deadline = time.monotonic() + TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            message = self.receive()
            if message.get("id") == self.last_id and "method" not in message:
                if "error" in message:
                    raise RequestError(f"{method}: {message['error']}")
                return message["result"]
            self.dispatch(message)
        raise TimeoutError(f"{method}: no answer within {TIMEOUT_SECONDS} s")

    def pump(self, seconds: float) -> None:
        """Read what the server sends for `seconds`, and pass its notifications on."""
        deadline = time.monotonic() + seconds
        while (left := deadline - time.monotonic()) > 0:
            if self.buffer or select.select([self.sock], [], [], left)[0]:
                self.dispatch(self.receive())

    def dispatch(self, message: dict) -> None:
        if "id" not in message and self.on_notification is not None:
            self.on_notification(message)

    def handshake(self) -> None:
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall(
            "GET / HTTP/1.1\r\nHost: localhost\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
            f"Sec-WebSocket-Version: 13\r\nSec-WebSocket-Key: {key}\r\n\r\n".encode()
        )
        while b"\r\n\r\n" not in self.buffer:
            self.fill()
        head, _, self.buffer = self.buffer.partition(b"\r\n\r\n")
        if not head.startswith(b"HTTP/1.1 101"):
            raise OSError("the App Server refused the WebSocket")

    def send(self, message: dict) -> None:
        payload = json.dumps(message).encode()
        size = len(payload)
        if size < 126:
            header = struct.pack("!BB", 0x81, 0x80 | size)
        else:  # Vox sends nothing near 64 KiB
            header = struct.pack("!BBH", 0x81, 0x80 | 126, size)
        mask = os.urandom(4)  # a client must mask every frame
        self.sock.sendall(header + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def receive(self) -> dict:
        data = b""
        while True:
            first, second = self.take(2)
            size = second & 0x7F
            if size == 126:
                size = struct.unpack("!H", self.take(2))[0]
            elif size == 127:
                size = struct.unpack("!Q", self.take(8))[0]
            payload = self.take(size)
            opcode = first & 0x0F
            if opcode == CLOSE:
                raise OSError("the App Server closed the WebSocket")
            if opcode in (PING, PONG):
                continue
            data += payload
            if first & 0x80:
                return json.loads(data)

    def take(self, count: int) -> bytes:
        while len(self.buffer) < count:
            self.fill()
        data, self.buffer = self.buffer[:count], self.buffer[count:]
        return data

    def fill(self) -> None:
        chunk = self.sock.recv(65536)
        if not chunk:
            raise OSError("the App Server closed the connection")
        self.buffer += chunk
