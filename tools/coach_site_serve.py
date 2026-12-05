"""Serve the built coach site locally, always in its newest version.

Each browser keeps its own data. `/overzetten` copies the data saved from one
browser on this Mac into the browser that opens it (local only, never published).
`/nieuw` shows the site as a new visitor sees it, on any address except Tim's own.
`--phone` also serves the site to devices on the same wifi, for testing on a phone.
"""

from __future__ import annotations

import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from tools.coach_site_build import OUTPUT

PORT = 8765
HOSTS = {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}
TRANSFER = Path("output/coach_transfer.json")  # outside the site folder, so it can never go online
MAX_BYTES = 5_000_000

PAGE = """<!doctype html><html lang="nl"><meta charset="utf-8"><title>Gegevens overzetten</title>
<p>Je gegevens worden overgezet.</p>
<script>
const data = __DATA__;
const stamp = __STAMP__;
// Once per browser: opening the link again must not undo newer trainings.
if (localStorage.getItem("loopcoach-transfer") !== stamp) {
  const old = localStorage.getItem("loopcoach");
  if (old) localStorage.setItem("loopcoach-before-transfer", old);
  localStorage.setItem("loopcoach", JSON.stringify(data));
  localStorage.removeItem("loopcoach-draft");
  localStorage.setItem("loopcoach-transfer", stamp);
}
location.replace("/#vandaag");
</script></html>"""


OWN_HOST = f"localhost:{PORT}"  # Tim's real data lives in the browser under this address
NEW_VISITOR = """<!doctype html><html lang="nl"><meta charset="utf-8"><title>Nieuwe bezoeker</title>
<p>Je begint als nieuwe bezoeker.</p>
<script>
localStorage.clear();
sessionStorage.clear();
location.replace("/");
</script></html>"""


def transfer_page(path: Path) -> str:
    # "<" is escaped so that text in the data can never end the script.
    data = json.dumps(json.loads(path.read_text(encoding="utf-8"))).replace("<", "\\u003c")
    return PAGE.replace("__STAMP__", json.dumps(str(path.stat().st_mtime_ns))).replace("__DATA__", data)


class CoachHandler(SimpleHTTPRequestHandler):
    def end_headers(self) -> None:
        # Without this the browser may keep showing old files after an update.
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self) -> None:
        if self.path == "/nieuw":
            # Clearing data on localhost would wipe Tim's real trainings.
            if self.headers.get("Host") == OWN_HOST:
                return self.send_error(404)
            return self.send_page(NEW_VISITOR)
        if self.path != "/overzetten":
            return super().do_GET()
        if not self.from_this_mac() or not TRANSFER.exists():
            return self.send_error(404)
        self.send_page(transfer_page(TRANSFER))

    def from_this_mac(self) -> bool:
        # In phone mode other devices can reach the server; Tim's data never leaves this Mac.
        return self.client_address[0] == "127.0.0.1" and self.headers.get("Host") in HOSTS

    def send_page(self, html: str) -> None:
        body = html.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        # Only the coach page itself may save data, not another website.
        size = int(self.headers.get("Content-Length") or 0)
        own = self.from_this_mac() and self.headers.get("Origin") == f"http://{self.headers.get('Host')}"
        if self.path != "/overzetten" or not own or not 0 < size <= MAX_BYTES:
            return self.send_error(403)
        try:
            data = json.loads(self.rfile.read(size))
        except ValueError:
            return self.send_error(400)
        TRANSFER.write_text(json.dumps(data), encoding="utf-8")
        self.send_response(204)
        self.end_headers()


def wifi_address() -> str | None:
    """This Mac's address on the home network, for the link to open on a phone."""
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.168.0.1", 9))  # picks the wifi route; nothing is sent
            return s.getsockname()[0]
        except OSError:
            return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--phone", action="store_true", help="also serve to devices on the same wifi")
    phone = parser.parse_args().phone
    if phone:
        print(f"Open on your phone: http://{wifi_address()}:{PORT}/nieuw", flush=True)
    server = ThreadingHTTPServer(("0.0.0.0" if phone else "127.0.0.1", PORT), partial(CoachHandler, directory=str(OUTPUT)))
    server.serve_forever()
