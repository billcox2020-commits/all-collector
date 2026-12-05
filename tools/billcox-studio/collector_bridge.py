"""Turn one ALL COLLECTOR public record and selected local pictures into a review story."""
import argparse
import json
import re
import shutil
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pipeline import IMAGE_SUFFIXES, VAULT

PLATFORMS = {"YouTube Shorts": "youtube", "YouTube 롱폼": "youtube",
             "Instagram Reels": "instagram", "Instagram 게시물": "instagram", "Instagram 캐러셀": "instagram"}


def public_products(repo):
    def data(name):
        return json.loads((repo / "data" / f"{name}.json").read_text())

    changes = data("admin-overrides")
    hidden = set(changes["hidden_ids"])
    personal = data("personal-posts")["items"]
    active = [row for row in data("bunjang-active")["items"] if row.get("status") == "for_sale"]
    for row in personal + active:
        if row["id"] not in hidden:
            yield {**row, **changes["overrides"].get(row["id"], {}),
                   "id": row["id"], "source": row.get("source")}


def load_product(repo, product_id):
    matches = [row for row in public_products(repo) if row["id"] == product_id]
    if len(matches) != 1:
        raise ValueError("Expected exactly one eligible product")
    return matches[0]


def tracked(link, product_id, platform):
    url = urlsplit(link)
    if url.scheme != "https" or not url.hostname:
        return ""
    params = {key: value for key, value in parse_qsl(url.query) if not key.startswith("utm_")}
    params.update(utm_source=PLATFORMS[platform], utm_medium="social",
                  utm_campaign="billcox2027", utm_content=f"{product_id}-{list(PLATFORMS).index(platform)+1}")
    return urlunsplit(url._replace(query=urlencode(params)))


def prepare(repo, product_id, title_en, photos, folder, review_url):
    item = load_product(repo, product_id)
    if not re.fullmatch(r"[A-Za-z0-9-]{1,50}", product_id):
        raise ValueError("Invalid product ID")
    if not 1 <= len(photos) <= 10:
        raise ValueError("Select 1–10 review images")
    photos = [photo.resolve() for photo in photos]
    for photo in photos:
        if not photo.is_file() or photo.suffix.lower() not in IMAGE_SUFFIXES or photo.is_relative_to((VAULT / "private").resolve()):
            raise ValueError("Expected an eligible review image")
    folder.mkdir(parents=True, exist_ok=False)
    names = []
    for index, photo in enumerate(photos, 1):
        name = f"photo-{index:02d}{photo.suffix.lower()}"
        shutil.copyfile(photo, folder / name)
        names.append(name)
    title = str(item["title"])[:100]
    shots = [{"file": names[0], "seconds": 5, "ko": title, "en": title_en[:100]}]
    shots.extend({"file": name, "seconds": 5, "ko": "컬렉션 디테일", "en": "Collection details"} for name in names)
    shots.append({"file": names[-1], "seconds": 4, "ko": "ALL COLLECTOR에서 기록 보기",
                  "en": "Explore the record at ALL COLLECTOR"})
    link = review_url or item.get("source_url") or ""
    manifest = {"id": product_id.lower(), "product_id": product_id, "access": "review",
                "category": item.get("category") or "ALL COLLECTOR",
                "name": title, "name_en": title_en, "period": str(item.get("year") or "연도 미확인"),
                "material": " · ".join(filter(None, (str(item.get("brand") or ""), str(item.get("size") or ""), product_id))),
                "links": {platform: tracked(link, product_id, platform) for platform in PLATFORMS},
                "shots": shots}
    path = folder / "story.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    parser.add_argument("product_id")
    parser.add_argument("--title-en", required=True)
    parser.add_argument("--photo", type=Path, action="append", required=True)
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--review-url", default="")
    args = parser.parse_args()
    print(prepare(args.repo, args.product_id, args.title_en, args.photo, args.folder, args.review_url))
