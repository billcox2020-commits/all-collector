"""Read-only verification of first-party APIs using pre-authorized server-side tokens."""
import argparse
import json
import os
import re
from datetime import date, timedelta
from urllib.error import HTTPError, URLError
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


def instagram(token):
    version = os.environ.get("BILLCOX_META_API_VERSION", "")
    if not re.fullmatch(r"v\d{1,2}\.\d", version):
        return {"status": "api_version_required"}
    root = f"https://graph.instagram.com/{version}"
    user = read(root + "/me", token, fields="user_id")
    user_id = str(user.get("user_id", ""))
    if not re.fullmatch(r"\d+", user_id):
        return {"status": "instagram_user_id_missing"}
    media = read(f"{root}/{user_id}/media", token, fields="id,media_type,permalink,timestamp", limit=5)
    return {"status": "connected", "sample_media_count": len(media.get("data", []))}


def probe(platform, token, check):
    if not token:
        return {"status": "token_missing"}
    try:
        return check(token)
    except HTTPError as error:
        return {"status": "http_error", "http": error.code}
    except (URLError, TimeoutError, ValueError):
        return {"status": "request_failed", "platform": platform}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("platform", choices=["youtube", "instagram", "all"], default="all", nargs="?")
    args = parser.parse_args()
    checks = {"youtube": youtube, "instagram": instagram}
    print(json.dumps({name: probe(name, os.environ.get(f"BILLCOX_{name.upper()}_TOKEN"), check)
                      for name, check in checks.items() if args.platform in ("all", name)}, indent=2))
