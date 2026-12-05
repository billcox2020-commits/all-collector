"""Map captions from a read-only Instagram media export to public catalog IDs."""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

from collector_bridge import public_products

PRODUCT_ID = re.compile(r"(?<![A-Z0-9-])(?:BJ|ARCHIVE)-[A-Z0-9]+(?![A-Z0-9-])", re.I)
URL = re.compile(r"https://[^\s<>\"]+", re.I)


def canonical_url(value):
    try:
        url = urlsplit(value.rstrip(".,);]"))
        return (url.hostname, url.path.rstrip("/")) if url.scheme.lower() == "https" and url.hostname else None
    except ValueError:
        return None


def match_media(products, media):
    by_id = defaultdict(list)
    by_url = defaultdict(list)
    for row in products:
        by_id[row["id"].upper()].append(row["id"])
        link = canonical_url(row.get("source_url") or "")
        if link:
            by_url[link].append(row["id"])
    for post in media:
        caption = post.get("caption") or ""
        matches = [by_id[id.upper()] for id in PRODUCT_ID.findall(caption)]
        matches.extend(by_url[canonical_url(url)] for url in URL.findall(caption))
        candidates = sorted({id for group in matches for id in group})
        ambiguous = len(candidates) > 1 or any(len(group) > 1 for group in matches)
        status = "ambiguous" if ambiguous else "matched" if candidates else "unmatched"
        yield {"media_id": post["id"], "status": status, "product_ids": candidates}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    parser.add_argument("media_export", type=Path)
    args = parser.parse_args()
    media = json.loads(args.media_export.read_text())
    print(json.dumps(list(match_media(public_products(args.repo), media["data"])),
                     ensure_ascii=False, indent=2))
