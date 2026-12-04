"""Serve the built coach site locally, always in its newest version."""

from __future__ import annotations

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from tools.coach_site_build import OUTPUT

PORT = 8765


class FreshHandler(SimpleHTTPRequestHandler):
    def end_headers(self) -> None:
        # Without this the browser may keep showing old files after an update.
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), partial(FreshHandler, directory=str(OUTPUT))).serve_forever()
