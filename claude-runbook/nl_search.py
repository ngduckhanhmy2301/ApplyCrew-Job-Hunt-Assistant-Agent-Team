"""Backup job search for RUNBOOK-NL.md: LinkedIn's public (guest) job search, Netherlands only.

    python claude-runbook/nl_search.py [--days 7] [--pages 3] [--out jobs_raw.tsv] [keywords ...]

Filters on LinkedIn's "Internship" experience level and the given posting age. Writes one line per job:
ID, title, company, location, posted date, link (tab-separated), the format fetch_postings.py reads.
"""

import argparse
import random
import sys
import time

import requests
from bs4 import BeautifulSoup

URL = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
NETHERLANDS_GEO_ID = "102890719"
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/120 Safari/537.36", "Accept-Language": "en-US,en;q=0.9"}
DEFAULT_KEYWORDS = ["brand strategy intern", "marketing intern", "communications intern",
                    "content intern", "social media intern", "research insights intern",
                    # NGOs / non-profits / international organisations
                    "NGO communications intern", "non-profit intern", "advocacy intern", "humanitarian intern"]


def get(params: dict, tries: int = 4):
    for n in range(tries):
        r = requests.get(URL, params=params, headers=H, timeout=25)
        if r.status_code == 200:
            return r.text
        if r.status_code in (429, 999, 503):
            time.sleep(8 * (n + 1) + random.random() * 4)
            continue
        return None
    return None


def search(keywords: list[str], days: int, pages: int) -> dict:
    jobs = {}
    for kw in keywords:
        for page in range(pages):
            html = get({"keywords": kw, "location": "Netherlands", "geoId": NETHERLANDS_GEO_ID,
                        "f_E": "1", "f_TPR": f"r{days * 86400}", "start": page * 10})
            if not html:
                break
            cards = BeautifulSoup(html, "html.parser").select("div.base-card, li")
            found = 0
            for c in cards:
                urn = c.get("data-entity-urn", "") or (c.select_one("[data-entity-urn]") or {}).get("data-entity-urn", "")
                if "jobPosting:" not in urn:
                    continue
                jid = urn.rsplit(":", 1)[1]
                t = lambda sel: (c.select_one(sel).get_text(" ", strip=True) if c.select_one(sel) else "")
                when = c.select_one("time")
                jobs.setdefault(jid, {
                    "title": t("h3.base-search-card__title"),
                    "company": t("h4.base-search-card__subtitle"),
                    "location": t("span.job-search-card__location"),
                    "posted": when.get("datetime", "") if when else "",
                    "link": f"https://www.linkedin.com/jobs/view/{jid}/",
                    "keyword": kw,
                })
                found += 1
            print(f"{kw!r} page {page}: {found} cards", file=sys.stderr)
            if found < 10:
                break
            time.sleep(2 + random.random() * 2)
    return jobs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("keywords", nargs="*", default=DEFAULT_KEYWORDS)
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--pages", type=int, default=3)
    ap.add_argument("--out", default="jobs_raw.tsv")
    a = ap.parse_args()
    jobs = search(a.keywords, a.days, a.pages)
    with open(a.out, "w", encoding="utf-8") as f:
        for jid, j in jobs.items():
            f.write("\t".join([jid, j["title"], j["company"], j["location"], j["posted"], j["link"]]) + "\n")
    print(f"{len(jobs)} jobs -> {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
