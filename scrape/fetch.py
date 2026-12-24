"""Save every Metal Archives page Doom Finder could need, so later changes need no new scrape.

Usage:  python scrape/fetch.py            (all of 2020-2026)
        python scrape/fetch.py 2026       (only the years given)

Stop with Ctrl+C at any time; run it again and it carries on where it left off.
It saves raw pages (gzipped) under scrape/cache/:
    search/<year>-<offset>.json.gz   doom full-length search results, every subgenre
    band/<id>.html.gz                band page: details and all lineup tabs
    disco/<id>.html.gz               full discography
    links/<id>.html.gz               band links (Bandcamp, official site, ...)
    album/<id>.html.gz               album page: date, label, tracklist, lineup
To refresh something, delete its file and run again.
"""
import gzip
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

SITE = "https://www.metal-archives.com"
AGENT = "doom-finder-scraper/1.0 (personal hobby project)"
DELAY = 3.0  # the Crawl-delay in the site's robots.txt
CACHE = Path(__file__).resolve().parent / "cache"
CURL = shutil.which("curl")


class Refused(Exception):
    pass


def download(url):
    """Return the page, or None if it does not exist. Stops the run if the site refuses us."""
    for attempt in range(4):
        time.sleep(DELAY)
        r = subprocess.run([CURL, "-s", "-g", "--max-time", "60", "-A", AGENT, "-w", "\n%{http_code}", url],
                           capture_output=True)
        body, _, code = r.stdout.decode("utf8", "replace").rpartition("\n")
        if code in ("403", "429") or "Just a moment" in body[:600]:
            raise Refused(f"the site refused {url} (HTTP {code})")
        if code == "200" and body.strip():
            return body
        if code == "404":
            return None
        time.sleep(30 * (attempt + 1))  # network trouble or a server error
    raise Refused(f"no usable answer for {url} (HTTP {code})")


def cached(name, url):
    path = CACHE / name
    if path.exists():
        return gzip.decompress(path.read_bytes()).decode("utf8")
    body = download(url)
    if body is None:
        print("  missing:", url)
        return ""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    tmp.write_bytes(gzip.compress(body.encode("utf8")))
    tmp.replace(path)  # never leaves a half-written file behind
    return body


def search(year):
    """All doom full-lengths of one year as (band id, band url, album id, album url)."""
    rows, start = [], 0
    while True:
        url = (f"{SITE}/search/ajax-advanced/searching/albums/?releaseYearFrom={year}&releaseMonthFrom=1"
               f"&releaseYearTo={year}&releaseMonthTo=12&releaseType[]=1&genre=doom"
               f"&iDisplayStart={start}&iDisplayLength=200")
        data = json.loads(cached(f"search/{year}-{start}.json.gz", url))
        rows += data["aaData"]
        start += 200
        if start >= int(data["iTotalRecords"]):
            break
    found = []
    for row in rows:
        # split releases list several bands in the first column
        album = re.search(r'href="([^"]+/albums/[^"]+/(\d+))"', row[1])
        for band in re.finditer(r'href="([^"]+/bands/[^"]+/(\d+))"', row[0]):
            found.append((band.group(2), band.group(1), album.group(2), album.group(1)))
    return found


def main():
    years = [int(a) for a in sys.argv[1:]] or range(2020, 2027)
    if not CURL:
        sys.exit("curl was not found on PATH")
    found = []
    for year in years:
        found += search(year)
        print(year, "searched")
    jobs = {}
    for band_id, band_url, _, _ in found:
        jobs[f"band/{band_id}.html.gz"] = band_url
        jobs[f"disco/{band_id}.html.gz"] = f"{SITE}/band/discography/id/{band_id}/tab/all"
        jobs[f"links/{band_id}.html.gz"] = f"{SITE}/link/ajax-list/type/band/id/{band_id}"
    for _, _, album_id, album_url in found:
        jobs[f"album/{album_id}.html.gz"] = album_url
    todo = [(n, u) for n, u in jobs.items() if not (CACHE / n).exists()]
    print(f"{len(jobs)} pages in total, {len(todo)} still to fetch, "
          f"at least {len(todo) * DELAY / 3600:.1f} hours")
    for i, (name, url) in enumerate(todo, 1):
        cached(name, url)
        if i % 50 == 0 or i == len(todo):
            print(f"{i}/{len(todo)}", flush=True)
    print("done")


if __name__ == "__main__":
    try:
        main()
    except Refused as e:
        sys.exit(f"Stopped: {e}. What was fetched is saved. Do not retry right away.")
    except KeyboardInterrupt:
        sys.exit("Stopped. Run again to carry on.")
