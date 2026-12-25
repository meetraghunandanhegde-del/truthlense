"""Dual-stack IPv4 + IPv6 launcher for TruthLens FastAPI backend on Windows."""
from __future__ import annotations

import socket
import uvicorn

from app.main import app


def create_dual_stack_socket(port: int = 8000) -> socket.socket:
    sock = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    # Disable IPV6_V6ONLY so Windows accepts both IPv4 (127.0.0.1) and IPv6 (::1 / localhost)
    sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
    sock.bind(("::", port))
    sock.listen(128)
    sock.setblocking(False)
    return sock


if __name__ == "__main__":
    sock = create_dual_stack_socket(8000)
    config = uvicorn.Config(app, log_level="info")
    server = uvicorn.Server(config)
    server.run(sockets=[sock])
