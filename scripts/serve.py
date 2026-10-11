#!/usr/bin/env python3
"""Static server for web/. The views fetch JSON, so file:// will not work."""

from __future__ import annotations

import http.server
import socketserver
import sys
from functools import partial

from common import WEB


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    handler = partial(http.server.SimpleHTTPRequestHandler, directory=str(WEB))
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", port), handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print()


if __name__ == "__main__":
    main()
