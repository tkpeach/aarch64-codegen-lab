#!/usr/bin/env python3
"""Doc-UX Suite - Portable Documentation Portal & Auto-Save Server.

A zero-dependency HTTP server that:
1. Dynamically scans and renders a unified portal home page at '/' for all documents/units.
2. Serves documentation HTML files and linked static assets (code, diagrams, evidence).
3. Safely handles interactive auto-save POST requests to write form values directly back to HTML files.

Usage:
  python3 serve.py [--root DIR] [--port PORT] [--host HOST]
"""
import argparse
from html import escape, unescape
from http import HTTPStatus
from http.server import HTTPServer, SimpleHTTPRequestHandler
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

PORTAL_TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{portal_title}</title>
  <style>
    :root {{
      color-scheme: light dark;
      font: 16px/1.6 system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      --bg: Canvas;
      --text: CanvasText;
      --border: color-mix(in srgb, CanvasText 15%, transparent);
      --card-bg: color-mix(in srgb, CanvasText 2%, Canvas);
      --accent: #2563eb;
    }}
    body {{ margin: 0; background: color-mix(in srgb, CanvasText 2%, Canvas); color: var(--text); }}
    main {{ max-width: 48rem; margin: auto; padding: 2.5rem 1.25rem 4rem; }}
    h1 {{ margin-bottom: .25rem; font-size: 1.85rem; }}
    .subtitle {{ color: color-mix(in srgb, CanvasText 70%, Canvas); margin-bottom: 2rem; }}
    .unit-card {{
      background: Canvas;
      border: 1px solid var(--border);
      border-radius: .55rem;
      padding: 1.25rem 1.5rem;
      margin-bottom: 1.25rem;
      box-shadow: 0 1px 3px rgba(0,0,0,.04);
      transition: border-color .15s ease, transform .15s ease;
    }}
    .unit-card:hover {{
      border-color: color-mix(in srgb, CanvasText 40%, transparent);
    }}
    .unit-badge {{
      display: inline-block;
      font-size: .8rem;
      font-weight: 600;
      padding: .2rem .55rem;
      border-radius: .25rem;
      background: var(--accent);
      color: #fff;
      margin-bottom: .5rem;
    }}
    .unit-title {{ margin: 0 0 .5rem; font-size: 1.25rem; }}
    .unit-title a {{ color: inherit; text-decoration: none; }}
    .unit-title a:hover {{ text-decoration: underline; }}
    .unit-desc {{ margin: 0 0 .75rem; color: color-mix(in srgb, CanvasText 80%, Canvas); font-size: .95rem; }}
    .meta-bar {{ font-size: .85rem; color: color-mix(in srgb, CanvasText 60%, Canvas); }}
    .empty-state {{ text-align: center; padding: 3rem; color: color-mix(in srgb, CanvasText 60%, Canvas); }}
  </style>
</head>
<body>
<main>
  <h1>{portal_title}</h1>
  <div class="subtitle">{portal_subtitle}</div>
  <div class="unit-list">
    {cards_html}
  </div>
</main>
</body>
</html>
"""


def extract_html_metadata(file_path: Path):
    """Extract title and first paragraph description from HTML file."""
    try:
        content = file_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return {"title": file_path.stem, "desc": "", "badge": "文档"}

    title_match = re.search(r"<title>(.*?)</title>", content, re.IGNORECASE | re.DOTALL)
    title = title_match.group(1).strip() if title_match else file_path.stem

    # Extract first heading 1 if available
    h1_match = re.search(r"<h1>(.*?)</h1>", content, re.IGNORECASE | re.DOTALL)
    if h1_match:
        title = re.sub(r"<[^>]+>", "", h1_match.group(1)).strip()

    # Extract first paragraph
    desc_match = re.search(r"<p\b[^>]*>(.*?)</p>", content, re.IGNORECASE | re.DOTALL)
    desc = re.sub(r"<[^>]+>", "", desc_match.group(1)).strip() if desc_match else ""

    badge = "学习专题" if "Unit-" in file_path.stem or "P" in file_path.stem else "文档模块"
    return {"title": title, "desc": desc, "badge": badge}


def build_portal_html(root_dir: Path, title: str, subtitle: str) -> str:
    """Scan root_dir for HTML files and generate portal dashboard."""
    html_files = []
    # Search common folders: learning/checkpoints, docs, or root
    candidates = list(root_dir.glob("**/*.html"))
    # Filter out templates and temporary files
    for p in sorted(candidates):
        if "node_modules" in p.parts or "template" in p.name.lower() or p.name == "index.html":
            continue
        # Prefer learning/checkpoints or docs
        html_files.append(p)

    cards = []
    for f in html_files:
        meta = extract_html_metadata(f)
        rel_path = f.relative_to(root_dir).as_posix()
        card_html = f"""
        <div class="unit-card">
          <span class="unit-badge">{escape(meta['badge'])}</span>
          <h2 class="unit-title"><a href="/{escape(rel_path)}">{escape(meta['title'])}</a></h2>
          <p class="unit-desc">{escape(meta['desc'])}</p>
          <div class="meta-bar">路径: <code>{escape(rel_path)}</code></div>
        </div>
        """
        cards.append(card_html)

    cards_html = "\n".join(cards) if cards else '<div class="empty-state">未发现文档 HTML 文件</div>'
    return PORTAL_TEMPLATE.format(
        portal_title=escape(title),
        portal_subtitle=escape(subtitle),
        cards_html=cards_html
    )


class DocUXHandler(SimpleHTTPRequestHandler):
    root_dir: Path
    portal_title: str
    portal_subtitle: str

    def translate_path(self, path):
        """Map URL path to directory path safely within root_dir."""
        path = unquote(urlsplit(path).path)
        rel_path = path.lstrip("/")
        target = (self.root_dir / rel_path).resolve()
        if not target.is_relative_to(self.root_dir):
            return ""
        return str(target)

    def do_GET(self):
        path = unquote(urlsplit(self.path).path)

        # Serve portal index
        if path in {"", "/", "/index.html"}:
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            content = build_portal_html(self.root_dir, self.portal_title, self.portal_subtitle).encode("utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return

        target_str = self.translate_path(self.path)
        if not target_str or not os.path.exists(target_str):
            self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return

        super().do_GET()

    def do_POST(self):
        """Handle autosave updates to HTML textareas."""
        target_str = self.translate_path(self.path)
        if not target_str or not target_str.endswith(".html") or not os.path.isfile(target_str):
            self.send_error(HTTPStatus.BAD_REQUEST, "Target must be an existing HTML document")
            return

        # Security check: Host & Origin
        allowed_hosts = {
            f"127.0.0.1:{self.server.server_port}",
            f"localhost:{self.server.server_port}",
        }
        host = self.headers.get("Host")
        origin = self.headers.get("Origin")
        allowed_origins = {f"http://{h}" for h in allowed_hosts}

        if host not in allowed_hosts or (origin is not None and origin not in allowed_origins):
            self.send_error(HTTPStatus.FORBIDDEN, "Invalid Host or Origin header")
            return

        content_len = int(self.headers.get("Content-Length", 0))
        if content_len <= 0 or content_len > 10 * 1024 * 1024:
            self.send_error(HTTPStatus.BAD_REQUEST, "Invalid content length")
            return

        try:
            payload = json.loads(self.rfile.read(content_len).decode("utf-8"))
        except Exception:
            self.send_error(HTTPStatus.BAD_REQUEST, "Malformed JSON")
            return

        target_path = Path(target_str)
        try:
            content = target_path.read_text(encoding="utf-8")
        except Exception as e:
            self.send_error(HTTPStatus.INTERNAL_SERVER_ERROR, f"Failed to read file: {e}")
            return

        # Replace textarea values safely
        for name, value in payload.items():
            if not isinstance(name, str) or not isinstance(value, str):
                continue
            escaped_val = escape(value, quote=False)
            pattern = re.compile(
                rf'(<textarea\b[^>]*\bname="{re.escape(name)}"[^>]*>)(.*?)(</textarea>)',
                re.DOTALL | re.IGNORECASE
            )
            content = pattern.sub(rf'\g<1>{escaped_val}\g<3>', content)

        try:
            target_path.write_text(content, encoding="utf-8")
        except Exception as e:
            self.send_error(HTTPStatus.INTERNAL_SERVER_ERROR, f"Failed to write file: {e}")
            return

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"status":"saved"}')


def main():
    parser = argparse.ArgumentParser(description="Doc-UX Portable Server")
    parser.add_argument("--root", type=str, default=".", help="Project workspace root directory")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Host to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Port to listen on (default: 8765)")
    parser.add_argument("--title", type=str, default="Doc-UX Documentation & Learning Portal", help="Portal title")
    parser.add_argument("--subtitle", type=str, default="Interactive Technical Modules & Exercise Verification", help="Portal subtitle")
    args = parser.parse_args()

    root_dir = Path(args.root).resolve()
    DocUXHandler.root_dir = root_dir
    DocUXHandler.portal_title = args.title
    DocUXHandler.portal_subtitle = args.subtitle

    with HTTPServer((args.host, args.port), DocUXHandler) as server:
        port = server.server_port
        print(f"=======================================================", flush=True)
        print(f"  Doc-UX Server is running!", flush=True)
        print(f"  Portal Home: http://{args.host}:{port}/", flush=True)
        if args.host == "127.0.0.1":
            print(f"  Local alias: http://localhost:{port}/", flush=True)
        print(f"  Serving directory: {root_dir}", flush=True)
        print(f"=======================================================", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down server.")


if __name__ == "__main__":
    main()
