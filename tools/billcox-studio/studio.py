"""Owner-only review dashboard. All actions are local."""
import argparse
import json
import mimetypes
import re
import sqlite3
from contextlib import closing
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from pipeline import EXPORTS, ROOT

DATABASE = ROOT / "studio.sqlite"
BLOG_PREVIEW = None
BLOG_FILES = {"index.html", "archive.js", "archive.css", "public-index.json"}
ASSET = re.compile(r"(?:vertical\.mp4|landscape\.mp4|carousel-\d{2}\.jpg|thumbnail\.jpg|(?:ko|en)\.srt|drafts\.json)")
VERSION = re.compile(r"[a-z0-9-]{1,60}-[a-f0-9]{16}")
STATUSES = {"검토 대기", "수정 요청", "승인"}
COUNTS = ("views", "actions", "clicks")


def versions():
    if not EXPORTS.exists():
        return {}
    return {folder.name: json.loads((folder / "drafts.json").read_text())
            for folder in sorted(EXPORTS.iterdir())
            if VERSION.fullmatch(folder.name) and (folder / "drafts.json").is_file()}


def database():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("""CREATE TABLE IF NOT EXISTS reviews (
        id INTEGER PRIMARY KEY, version TEXT, platform TEXT, status TEXT, scheduled TEXT,
        views INTEGER, actions INTEGER, clicks INTEGER,
        recorded TEXT DEFAULT (strftime('%Y-%m-%d %H:%M:%S', 'now')))""")
    return connection


class Studio(BaseHTTPRequestHandler):
    def reply(self, content, content_type, status=200, extra=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(content)

    def json(self, value, status=200):
        self.reply(json.dumps(value, ensure_ascii=False).encode(), "application/json", status)

    def do_GET(self):
        self.get()

    def get(self):
        path = urlsplit(self.path).path
        if path in ("/", "/app.js", "/style.css"):
            name = "index.html" if path == "/" else path[1:]
            self.reply((ROOT / "web" / name).read_bytes(), mimetypes.guess_type(name)[0] + "; charset=utf-8")
            return
        if BLOG_PREVIEW and path.startswith("/blog/"):
            name = path.removeprefix("/blog/") or "index.html"
            if name not in BLOG_FILES:
                return self.send_error(404)
            file = BLOG_PREVIEW / name
            if not file.is_file():
                return self.send_error(404)
            return self.reply(file.read_bytes(), mimetypes.guess_type(name)[0] + "; charset=utf-8")
        if path == "/api/state":
            with closing(database()) as db:
                history = [dict(row) for row in db.execute("SELECT * FROM reviews ORDER BY id DESC")]
            projects = {key: {"drafts": drafts, "assets": sorted(
                file.name for file in (EXPORTS / key).iterdir() if ASSET.fullmatch(file.name))}
                for key, drafts in versions().items()}
            self.json({"projects": projects, "history": history, "blog_preview": bool(BLOG_PREVIEW)})
            return
        match = re.fullmatch(r"/media/([^/]+)/([^/]+)", path)
        if match:
            version, name = match.groups()
            if not VERSION.fullmatch(version) or not ASSET.fullmatch(name):
                return self.send_error(404)
            file = EXPORTS / version / name
            if not file.is_file() or not file.resolve().is_relative_to(EXPORTS.resolve()):
                return self.send_error(404)
            kind = mimetypes.guess_type(name)[0] if not name.endswith(".srt") else "text/plain; charset=utf-8"
            size = file.stat().st_size
            start, end = 0, size - 1
            extra = {"Accept-Ranges": "bytes"}
            status = 200
            header = self.headers.get("Range")
            if header:
                requested = re.fullmatch(r"bytes=(\d*)-(\d*)", header)
                if not requested or not any(requested.groups()):
                    return self.reply(b"", kind, 416, {"Content-Range": f"bytes */{size}"})
                low, high = requested.groups()
                start = int(low) if low else max(0, size - int(high))
                end = min(int(high), end) if low and high else end
                if start > end:
                    return self.reply(b"", kind, 416, {"Content-Range": f"bytes */{size}"})
                status = 206
                extra["Content-Range"] = f"bytes {start}-{end}/{size}"
            with file.open("rb") as stream:
                stream.seek(start)
                self.reply(stream.read(end - start + 1), kind, status, extra)
            return
        self.send_error(404)

    def do_POST(self):
        if self.path != "/api/review":
            return self.send_error(404)
        if self.headers.get("X-Billcox-Review") != "1" or self.headers.get_content_type() != "application/json":
            return self.json({"error": "요청 형식을 확인하세요."}, 403)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 4096:
                raise ValueError
            data = json.loads(self.rfile.read(length))
            version, platform, status, scheduled = (data[key] for key in ("version", "platform", "status", "scheduled"))
            if platform not in versions().get(version, {}) or status not in STATUSES:
                raise ValueError
            if scheduled and (not re.fullmatch(r"\d{4}-\d{2}-\d{2}", scheduled) or not date.fromisoformat(scheduled)):
                raise ValueError
            values = [data.get(key) for key in COUNTS]
            if any(value is not None and (type(value) is not int or not 0 <= value <= 10**12) for value in values):
                raise ValueError
        except (ValueError, TypeError, KeyError, AttributeError):
            return self.json({"error": "버전, 날짜 또는 지표를 확인하세요."}, 400)
        with closing(database()) as db, db:
            db.execute("""INSERT INTO reviews (version, platform, status, scheduled, views, actions, clicks)
                          VALUES (?, ?, ?, ?, ?, ?, ?)""", (version, platform, status, scheduled, *values))
        self.json({"saved": True}, 201)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3000)
    parser.add_argument("--blog-preview", type=Path)
    args = parser.parse_args()
    BLOG_PREVIEW = args.blog_preview
    ThreadingHTTPServer((args.host, args.port), Studio).serve_forever()
