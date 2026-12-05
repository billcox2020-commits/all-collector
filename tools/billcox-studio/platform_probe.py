"""Read-only verification of first-party APIs using pre-authorized server-side tokens."""
import argparse
import json
import os
import re
from datetime import date, timedelta
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def read(endpoint, token, **params):
    req = Request(endpoint + "?" + urlencode(params), headers={"Authorization": f"Bearer {token}"})
    with urlopen(req, timeout=20) as response:
        return json.load(response)


def youtube(token):
    root = "https://www.googleapis.com/youtube/v3"
    channel = read(root + "/channels", token, part="id", mine="true", maxResults=1)
    if not channel.get("items"):
        return {"status": "account_has_no_channel"}
    end = date.today() - timedelta(days=1)
    report = read("https://youtubeanalytics.googleapis.com/v2/reports", token,
                  ids="channel==MINE", startDate=(end - timedelta(days=29)).isoformat(),
                  endDate=end.isoformat(), metrics="views,estimatedMinutesWatched,subscribersGained",
                  dimensions="day")
    return {"status": "connected", "report_days": len(report.get("rows", [])),
            "metrics": [column["name"] for column in report.get("columnHeaders", [])]}


def instagram(token, destination=None):
    version = os.environ.get("BILLCOX_META_API_VERSION", "")
    if not re.fullmatch(r"v\d{1,2}\.\d", version):
        return {"status": "api_version_required"}
    root = f"https://graph.instagram.com/{version}"
    user = read(root + "/me", token, fields="user_id")
    user_id = str(user.get("user_id", ""))
    if not re.fullmatch(r"\d+", user_id):
        return {"status": "instagram_user_id_missing"}
    fields = "id,media_type,permalink,timestamp"
    if destination:
        fields += ",caption,media_url,thumbnail_url"
    media = read(f"{root}/{user_id}/media", token, fields=fields, limit=25 if destination else 5)
    entries = media.get("data", [])
    if destination:
        with destination.open("x", encoding="utf-8") as stream:
            json.dump({"data": entries}, stream, ensure_ascii=False, indent=2)
    return {"status": "connected", "sample_media_count": len(entries),
            "more_media_available": bool(media.get("paging", {}).get("next"))}


def probe(platform, token, check):
    if not token:
        return {"status": "token_missing"}
    try:
        return check(token)
    except HTTPError as error:
        return {"status": "http_error", "http": error.code}
    except (OSError, ValueError):
        return {"status": "request_failed", "platform": platform}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("platform", choices=["youtube", "instagram", "all"], default="all", nargs="?")
    parser.add_argument("--instagram-export", type=Path, help="New private path for up to 25 media records")
    args = parser.parse_args()
    if args.instagram_export and (args.platform == "youtube" or args.instagram_export.exists()):
        parser.error("Choose Instagram and specify a new private export path")
    checks = {"youtube": youtube, "instagram": lambda token: instagram(token, args.instagram_export)}
    print(json.dumps({name: probe(name, os.environ.get(f"BILLCOX_{name.upper()}_TOKEN"), check)
                      for name, check in checks.items() if args.platform in ("all", name)}, indent=2))
