#!/usr/bin/env python3
"""Read public MakerWorld market data for listing research (stdlib only, no login).

Status: Production helper

  hot                        trending topics with view counts
  suggest KEYWORD...         autocomplete completions of each keyword
  search KEYWORD... [--id N] top-20 competition per keyword; with --id, that model's rank
  model ID...                listing, profiles, low ratings and comments of a model

Requests run one at a time with a pause, at most 25 per run, and stop at the first
HTTP error. Exit 0 success, 1 request failed or model not public, 2 usage error.
"""
import argparse
import datetime as dt
import html
import json
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter

API = "https://api.bambulab.com/v1/"
PAUSE = 3  # seconds; about 20 unpaced requests got HTTP 429, 40 paced ones did not
MAX_REQUESTS = 25
TOP = 20
started = False


def get(path, **query):
    global started
    if started:
        time.sleep(PAUSE)
    started = True
    url = API + path + "?" + urllib.parse.urlencode(query)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8"}), timeout=20) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        hint = "rate limited, wait 10 minutes before the next run" if e.code == 429 else "the endpoint may have changed"
        sys.exit(f"{path}: HTTP {e.code} ({hint})")
    except (OSError, ValueError) as e:
        sys.exit(f"{path}: {e}")


def text(s, limit):
    s = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s or "")).split())
    return s if len(s) <= limit else s[:limit] + "…"


def age_days(model, now):
    return max(1, (now - dt.datetime.fromisoformat(model["createTime"].replace("Z", "+00:00"))).days)


def matches(keyword, model):
    """Every word of the keyword, or its plural, is a word of the title or tags."""
    listing = " ".join([model["title"], *(model["tags"] or [])]).casefold()
    return all(re.search(rf"(?<!\w){re.escape(w)}(s|es)?(?!\w)", listing) for w in keyword.casefold().split())


def summary(keyword, hits, now):
    """Competition among the models in the top results that really match the keyword."""
    hit = [m for m in hits[:TOP] if matches(keyword, m)]
    return {
        "match": len(hit),
        "median_dl": statistics.median(m["downloadCount"] for m in hit) if hit else 0,
        "median_dl_per_day": round(statistics.median(m["downloadCount"] / age_days(m, now) for m in hit), 2) if hit else 0,
        "new_90d": sum(age_days(m, now) <= 90 for m in hit),
    }


def hot(_):
    for i in get("search-service/search/hot-rank").get("items") or []:
        print(f'{i["rank"]}\t{i["query"]}\t{i.get("viewCount") or 0} views')


def suggest(args):
    for k in args.keyword:
        options = get("search-service/suggest2", keyword=k, include="popular").get("popular") or []
        print(f'{k}\t{", ".join(o["option"] for o in options) or "(none)"}')


def search(args):
    now = dt.datetime.now(dt.timezone.utc)
    tags, seen = Counter(), set()
    for k in args.keyword:
        hits = get("search-service/select/design2", keyword=k, limit=100 if args.id else TOP, offset=0).get("hits") or []
        s = summary(k, hits, now)
        print(f'## {k}: match {s["match"]}/{len(hits[:TOP])}, median downloads {s["median_dl"]:g} '
              f'({s["median_dl_per_day"]:g}/day), {s["new_90d"]} newer than 90 days')
        if args.id:
            rank = next((n for n, m in enumerate(hits, 1) if m["id"] == args.id), None)
            print(f"model {args.id}: " + (f"rank {rank}" if rank else f"not in the first {len(hits)} (a private model never is)"))
        for n, m in enumerate(hits[:TOP], 1):
            print(f'{n}\t{"=" if matches(k, m) else "~"}\t{m["id"]}\t{m["downloadCount"]} dl\t{m["printCount"]} prints\t'
                  f'{age_days(m, now)} d\t{m["title"]}')
            if matches(k, m) and m["id"] not in seen:
                seen.add(m["id"])
                tags.update({t.casefold() for t in m["tags"] or []})
        print()
    print("tags of matching models:", ", ".join(f"{t} {n}" for t, n in tags.most_common(30)))


def model(args):
    missing = False
    for i in args.id:
        d = get(f"design-service/design/{i}")
        if not d.get("id"):
            print(f"## {i}: not found or not public\n")
            missing = True
            continue
        profiles = d.get("instances") or []
        print(f'## {i}: {d["title"]}\nhttps://makerworld.com/en/models/{i}')
        print(f'{d["downloadCount"]} downloads, {d["printCount"]} prints, {d["likeCount"]} likes, since {d["createTime"][:10]}, '
              f'{"exclusive, " if d.get("isExclusive") else ""}{d["license"]}')
        print("category:", ", ".join(f'{c["name"]} ({c["id"]})' for c in d.get("categories") or []))
        print("tags:", ", ".join(d.get("tags") or []))
        print("cover:", d["coverUrl"])
        print(f'pictures: {len((d.get("designExtension") or {}).get("design_pictures") or [])}, profiles: {len(profiles)}')
        for p in profiles[:5]:
            print(f'  {p["title"]} ({p["printCount"]} prints)')
        print("description:", text(d.get("summary"), 1200))
        feedback = "comment-service/commentandrating"  # type 1 comments, type 2 ratings; sort 4 keeps only low ratings
        low = get(feedback, designId=i, offset=0, limit=50, type=2, sort=4).get("hits") or []
        comments = get(feedback, designId=i, offset=0, limit=50, type=1, sort=0).get("hits") or []
        print(f"{len(low)} low ratings, {len(comments)} comments read:")
        for f in low:
            if f["ratingItem"]["content"]:
                print(f'  {f["ratingItem"]["score"]}/5: {text(f["ratingItem"]["content"], 240)}')
        for f in comments:
            print(f'  comment: {text(f["comment"]["content"], 240)}')
        print()
    return missing


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("hot").set_defaults(run=hot, cost=lambda a: 1)
    s = sub.add_parser("suggest")
    s.add_argument("keyword", nargs="+")
    s.set_defaults(run=suggest, cost=lambda a: len(a.keyword))
    s = sub.add_parser("search")
    s.add_argument("keyword", nargs="+")
    s.add_argument("--id", type=int, help="report this model's rank in the first 100 results")
    s.set_defaults(run=search, cost=lambda a: len(a.keyword))
    s = sub.add_parser("model")
    s.add_argument("id", nargs="+", type=int)
    s.set_defaults(run=model, cost=lambda a: 3 * len(a.id))
    args = p.parse_args()
    if args.cost(args) > MAX_REQUESTS:
        p.error(f"needs {args.cost(args)} requests; the limit is {MAX_REQUESTS} per run")
    return 1 if args.run(args) else 0


if __name__ == "__main__":
    sys.exit(main())
