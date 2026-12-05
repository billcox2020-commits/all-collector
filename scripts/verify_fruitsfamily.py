#!/usr/bin/env python3
"""Compare saved listings against public product pages without writing inventory."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

SNAPSHOT = Path(__file__).resolve().parents[1] / "data" / "fruitsfamily.json"
PRODUCT_ID = re.compile(r"[a-z0-9]+")
STATE = re.compile(r'<script\s+id="__APOLLO_STATE__"[^>]*>(.*?)</script>', re.DOTALL)


def extract_product(html, expected_nickname):
    state = STATE.search(html)
    if state is None:
        raise ValueError("Public listing state unavailable")
    cache = json.loads(state.group(1))
    products = [
        response.get("seeProduct", {}).get("__ref")
        for key, response in cache.get("ROOT_QUERY", {}).items()
        if key.startswith("seeProductResponse(") and isinstance(response, dict)
        and response.get("code") == 200 and isinstance(response.get("seeProduct"), dict)
    ]
    if len(products) != 1:
        raise ValueError("Public listing could not be uniquely identified")
    product = cache.get(products[0], {})
    seller_ref = product.get("seller", {}).get("__ref", "")
    seller_id = cache.get(seller_ref, {}).get("id")
    seller = cache.get(f"UserNotMe:{seller_id}", {})
    if seller.get("nickname") != expected_nickname:
        raise ValueError("Public listing seller differs from the saved seller")
    return {
        "title": product.get("title"),
        "price_krw": product.get("price"),
        "size": product.get("size"),
        "status": {"selling": "for_sale", "sold": "sold"}.get(product.get("status"), "unknown"),
        "description": product.get("description"),
        "image_count": len(product.get("resizedSmallImages") or []),
    }


def verify(record, seller):
    listing_id = record["id"]
    if not PRODUCT_ID.fullmatch(listing_id):
        raise ValueError("Invalid saved product ID")
    url = f"https://fruitsfamily.com/product/{listing_id}/"
    try:
        with urlopen(url, timeout=15) as response:
            if not re.fullmatch(
                rf"https://(?:www\.)?fruitsfamily\.com/product/{listing_id}(?:/[^?#]*)?(?:\?[^#]*)?",
                response.url,
            ):
                raise ValueError("Unexpected public listing redirect")
            current = extract_product(response.read(2_000_000).decode("utf-8"), seller)
    except HTTPError as error:
        return {"id": listing_id, "status": "unverified", "reason": f"HTTP {error.code}"}
    except (URLError, TimeoutError):
        return {"id": listing_id, "status": "unverified", "reason": "Public page request failed"}
    except (ValueError, AttributeError, TypeError):
        return {"id": listing_id, "status": "unverified", "reason": "Public page schema, seller or URL could not be verified"}

    differences = {
        field: {"saved": record.get(field), "observed": value}
        for field, value in current.items()
        if field in {"title", "price_krw", "size", "status"} and record.get(field) != value
    }
    return {"id": listing_id, "status": "verified", "observed": current, "differences": differences}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="+", help="Saved FruitsFamily IDs to verify")
    args = parser.parse_args()
    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    records = {record["id"]: record for record in snapshot["records"]}
    selected = list(dict.fromkeys(args.ids))
    unknown = [listing_id for listing_id in selected if listing_id not in records]
    if unknown:
        parser.error("One or more IDs are absent from the saved snapshot")
    results = []
    for listing_id in selected:
        result = verify(records[listing_id], snapshot["seller"])
        results.append(result)
        if result.get("reason") in {"HTTP 401", "HTTP 403", "HTTP 429"}:
            break
    print(json.dumps({
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "snapshot": snapshot["collected_at"],
        "requested": len(selected),
        "results": results,
    }, ensure_ascii=False, indent=2))
    return int(any(result["status"] == "unverified" for result in results))


if __name__ == "__main__":
    raise SystemExit(main())
