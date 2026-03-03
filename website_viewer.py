#!/usr/bin/env python3
"""Local proxy viewer for remote websites.

Run:
  python website_viewer.py --target https://sites.google.com/site/qualitysweepingservice/
Then open:
  http://127.0.0.1:8787
"""

from __future__ import annotations

import argparse
import html
import http.server
import socketserver
import urllib.parse
import urllib.request
from typing import Dict


DEFAULT_TARGET = "https://sites.google.com/site/qualitysweepingservice/"


def _fetch(url: str) -> tuple[int, Dict[str, str], bytes]:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        status = response.getcode()
        headers = {k.lower(): v for k, v in response.headers.items()}
        body = response.read()
    return status, headers, body


def _build_home(target: str) -> bytes:
    escaped_target = html.escape(target, quote=True)
    proxied = f"/proxy?url={urllib.parse.quote(target, safe='')}"
    page = f"""<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
  <title>Website Viewer</title>
  <style>
    body {{ margin: 0; font-family: Arial, sans-serif; background: #f6f8fb; color: #1f2937; }}
    .bar {{ padding: 12px 16px; background: #0f172a; color: white; display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }}
    input[type=url] {{ flex: 1 1 420px; padding: 8px; border-radius: 8px; border: 1px solid #334155; }}
    button,a.btn {{ padding: 8px 12px; border: 0; border-radius: 8px; background: #2563eb; color: white; text-decoration: none; cursor: pointer; }}
    .note {{ font-size: 13px; opacity: 0.92; margin-left: auto; }}
    iframe {{ width: 100%; height: calc(100vh - 64px); border: 0; background: white; }}
  </style>
</head>
<body>
  <form class=\"bar\" method=\"get\" action=\"/\">
    <label for=\"target\"><strong>Target URL:</strong></label>
    <input id=\"target\" type=\"url\" name=\"target\" value=\"{escaped_target}\" required />
    <button type=\"submit\">Load</button>
    <a class=\"btn\" href=\"{html.escape(proxied, quote=True)}\" target=\"_blank\" rel=\"noopener\">Open proxied tab</a>
    <span class=\"note\">If embedded content is blocked, use “Open proxied tab”.</span>
  </form>
  <iframe src=\"{html.escape(proxied, quote=True)}\" title=\"Website Viewer\"></iframe>
</body>
</html>"""
    return page.encode("utf-8")


class ViewerHandler(http.server.BaseHTTPRequestHandler):
    target = DEFAULT_TARGET

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/":
            params = urllib.parse.parse_qs(parsed.query)
            target = params.get("target", [self.target])[0]
            self._send(200, {"Content-Type": "text/html; charset=utf-8"}, _build_home(target))
            return

        if parsed.path != "/proxy":
            self._send(404, {"Content-Type": "text/plain; charset=utf-8"}, b"Not found")
            return

        params = urllib.parse.parse_qs(parsed.query)
        url = params.get("url", [self.target])[0]
        if not (url.startswith("http://") or url.startswith("https://")):
            self._send(400, {"Content-Type": "text/plain; charset=utf-8"}, b"url must start with http:// or https://")
            return

        try:
            status, headers, body = _fetch(url)
        except Exception as err:  # noqa: BLE001
            msg = f"Proxy fetch failed for {url}: {err}".encode("utf-8")
            self._send(502, {"Content-Type": "text/plain; charset=utf-8"}, msg)
            return

        content_type = headers.get("content-type", "application/octet-stream")
        response_headers = {
            "Content-Type": content_type,
            "Cache-Control": "no-store",
            # Best-effort to allow rendering in iframe in local viewer.
            "X-Frame-Options": "",
            "Content-Security-Policy": "",
        }
        self._send(status, response_headers, body)

    def log_message(self, fmt, *args):
        # Keep output concise for local usage.
        return

    def _send(self, status: int, headers: Dict[str, str], body: bytes):
        self.send_response(status)
        for key, value in headers.items():
            if value == "":
                continue
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a local website viewer/proxy.")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8787, help="Port to bind (default: 8787)")
    parser.add_argument("--target", default=DEFAULT_TARGET, help="Default target URL")
    args = parser.parse_args()

    ViewerHandler.target = args.target

    with socketserver.TCPServer((args.host, args.port), ViewerHandler) as httpd:
        print(f"Website viewer running at http://{args.host}:{args.port}")
        print(f"Default target: {args.target}")
        print("Press Ctrl+C to stop.")
        httpd.serve_forever()


if __name__ == "__main__":
    main()
