"""Synchronize the official RSS or take in a supplied backup in a private vault."""
import argparse
import hashlib
import json
import re
import sqlite3
import xml.etree.ElementTree as ET
from contextlib import closing
from datetime import date
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen
from urllib.robotparser import RobotFileParser
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
BLOG = "bnr34_jeff"
FEED = f"https://rss.blog.naver.com/{BLOG}.xml"
LIMIT = 5 * 1024**2
TOPICS = {
    "자동차": r"자동차|슈퍼카|차량|포르쉐|페라리|엔진|오일|튜닝|주행",
    "JDM": r"jdm|gt[- ]?r|bnr34|스카이라인|닛산|일본차|수프라",
    "빈티지 컬렉션": r"컬렉션|빈티지|레어|아카이브|스니커|조던",
    "패션": r"패션|나이키|슈즈|자켓|재킷|의류|데님|신발",
    "복원·소재": r"복원|복구|소재|염색|리페어",
    "AI·프로젝트": r"\bai\b|codex|인공지능|커스텀",
}


class FeedDescription(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.text = []
        self.media = []
        self.feed(html)

    def handle_data(self, data):
        self.text.append(data.strip())

    def handle_starttag(self, tag, attrs):
        if tag not in {"img", "video", "source", "iframe"}:
            return
        src = dict(attrs).get("src") or ""
        url = urlsplit(src)
        if url.scheme == "https" and url.hostname:
            self.media.append({"type": "image" if tag == "img" else "video_ref", "url": src})


class PostBody(FeedDescription):
    def __init__(self, html):
        self.paragraph = False
        self.ignored = False
        super().__init__(html)

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        classes = values.get("class", "").split()
        if tag in {"script", "style"}:
            self.ignored = True
        if tag == "p" and "se-text-paragraph" in classes:
            self.paragraph = True
        if tag == "img" and "se-image-resource" in classes:
            super().handle_starttag(tag, [("src", values.get("data-lazy-src") or values.get("src", ""))])
        if tag in {"video", "source"} or (tag == "iframe" and "se-video" in values.get("class", "")):
            super().handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag == "p":
            self.paragraph = False
        if tag in {"script", "style"}:
            self.ignored = False

    def handle_data(self, data):
        if self.paragraph and not self.ignored:
            super().handle_data(data)


def capture(db, vault, url):
    key = post_id(url)
    canonical = f"https://m.blog.naver.com/{BLOG}/{key}"
    row = db.execute("SELECT rss FROM posts WHERE id=?", (key,)).fetchone()
    if not row or not row[0]:
        raise ValueError("Synchronize the post from official RSS first")
    with urlopen("https://m.blog.naver.com/robots.txt", timeout=12) as response:
        robots = RobotFileParser()
        robots.parse(response.read(LIMIT).decode().splitlines())
    if not robots.can_fetch("BILLCOXArchive", canonical):
        raise ValueError("Post path is disallowed by robots.txt")
    with urlopen(canonical, timeout=15) as response:
        if response.geturl() != canonical:
            raise ValueError("Post redirected outside its canonical address")
        raw = response.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("Post HTML exceeds the capture limit")
    body = PostBody(raw.decode("utf-8"))
    text = " ".join(filter(None, body.text))
    if not text and not body.media:
        raise ValueError("No matching public post body or media detected")
    known = json.loads(row[0])
    known.update(body=text, media=body.media, assets=[], source_url=canonical)
    result = normalize(known, vault, vault)
    result["html_sha256"] = blob(vault, raw)
    db.execute("UPDATE posts SET capture=? WHERE id=?", (json.dumps(result, ensure_ascii=False), key))
    return {"captured": 1, "body_chars": len(text), "media_refs": len(result["media"])}


def post_id(source):
    url = urlsplit(source)
    if url.scheme == "https" and url.hostname in {"blog.naver.com", "m.blog.naver.com"}:
        match = re.fullmatch(rf"/{BLOG}/(\d+)/?", url.path)
        if match:
            return match[1]
    raise ValueError("Expected a canonical jeff’s life post URL")


def blob(vault, data):
    digest = hashlib.sha256(data).hexdigest()
    path = vault / "blobs" / digest
    path.parent.mkdir(exist_ok=True, mode=0o700)
    try:
        with path.open("xb") as stream:
            stream.write(data)
    except FileExistsError:
        pass
    return digest


def feed_posts(raw):
    if len(raw) > LIMIT or re.search(br"<!\s*(?:DOCTYPE|ENTITY)", raw, re.I):
        raise ValueError("Unsupported RSS XML")
    channel = ET.fromstring(raw).find("channel")
    if channel is None:
        raise ValueError("RSS channel missing")
    for entry in channel.findall("item"):
        html = entry.findtext("description", "")
        description = FeedDescription(html)
        yield {"title": entry.findtext("title", ""), "source_url": entry.findtext("link", ""),
               "date": parsedate_to_datetime(entry.findtext("pubDate", "")).astimezone(ZoneInfo("Asia/Seoul")).date().isoformat(),
               "body": " ".join(filter(None, description.text)), "category": entry.findtext("category", ""),
               "media": description.media, "assets": []}


def normalize(row, folder, vault):
    key = post_id(row["source_url"])
    published = date.fromisoformat(row["date"]).isoformat()
    title = row["title"].strip()
    if not title:
        raise ValueError("Missing title")
    body = row.get("body", "")
    summary = " ".join((title, row.get("category", ""), body))
    assets = []
    for name in row.get("assets", []):
        file = (folder / name).resolve()
        if not file.is_relative_to(folder) or not file.is_file():
            raise ValueError("Invalid backup attachment path")
        assets.append({"name": file.name, "sha256": blob(vault, file.read_bytes())})
    return {"id": key, "title": title, "date": published,
            "source_url": f"https://m.blog.naver.com/{BLOG}/{key}",
            "body": body, "topics": [topic for topic, pattern in TOPICS.items()
                                     if re.search(pattern, summary, re.I)] or ["개인 기록"],
            "media": row.get("media", []), "assets": assets}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vault", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--rss", action="store_true")
    mode.add_argument("--rss-file", type=Path)
    mode.add_argument("--backup", type=Path)
    mode.add_argument("--capture-post")
    mode.add_argument("--export", type=Path, help="Explicit reviewed allowlist JSON")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    vault = args.vault.resolve()
    if vault.is_relative_to(ROOT) or ROOT.is_relative_to(vault):
        parser.error("Keep the private vault outside the Git checkout")
    vault.mkdir(parents=True, exist_ok=True, mode=0o700)

    with closing(sqlite3.connect(vault / "blog.sqlite")) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS posts (id TEXT PRIMARY KEY, rss TEXT, backup TEXT, capture TEXT)")
        if "capture" not in {column[1] for column in db.execute("PRAGMA table_info(posts)")}:
            db.execute("ALTER TABLE posts ADD COLUMN capture TEXT")
        if args.capture_post:
            print(json.dumps(capture(db, vault, args.capture_post)))
            return
        if args.export:
            if not args.output:
                parser.error("--export requires --output")
            approvals = json.loads(args.export.read_text())
            items = []
            for key, approved in approvals.items():
                saved = db.execute("SELECT COALESCE(backup, capture, rss) FROM posts WHERE id=?", (key,)).fetchone()
                if not saved:
                    raise ValueError(f"Unknown post ID: {key}")
                row = json.loads(saved[0])
                item = {key: row[key] for key in ("id", "title", "date", "source_url", "topics")}
                item["excerpt"] = approved.get("excerpt", "")[:400]
                item["product_ids"] = [id for id in approved.get("product_ids", [])
                                       if re.fullmatch(r"(?:ARCHIVE|BJ)-[A-Z0-9]+", id)]
                items.append(item)
            args.output.write_text(json.dumps({"items": items}, ensure_ascii=False, indent=2) + "\n")
            print(json.dumps({"allowlisted": len(items)}))
            return
        if args.backup:
            file = args.backup.resolve()
            raw = file.read_bytes()
            rows = json.loads(raw)["items"]
            folder, column = file.parent, "backup"
        else:
            if args.rss_file:
                raw = args.rss_file.read_bytes()
            else:
                with urlopen(FEED, timeout=20) as response:
                    raw = response.read(LIMIT + 1)
            rows = list(feed_posts(raw))
            folder, column = vault, "rss"
        snapshot = blob(vault, raw)
        counts = dict(new=0, updated=0, unchanged=0, failed=0)
        for index, row in enumerate(rows, 1):
            try:
                normalized = normalize(row, folder, vault)
                value = json.dumps(normalized, ensure_ascii=False, sort_keys=True)
                key = normalized["id"]
                existing = db.execute(f"SELECT {column} FROM posts WHERE id=?", (key,)).fetchone()
                if existing and existing[0] == value:
                    counts["unchanged"] += 1
                    continue
                counts["updated" if existing else "new"] += 1
                db.execute(f"INSERT INTO posts (id,{column}) VALUES (?,?) ON CONFLICT(id) DO UPDATE SET {column}=excluded.{column}",
                           (key, value))
            except (ValueError, TypeError, KeyError, AttributeError, OSError) as error:
                counts["failed"] += 1
                print(f"row {index}: {type(error).__name__}")
        print(json.dumps({"snapshot": snapshot, **counts}))
        if counts["failed"]:
            db.commit()
            raise SystemExit(1)


if __name__ == "__main__":
    main()
