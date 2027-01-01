"""Writes the latest blog posts into README.md (standard library only)."""
import html, re, urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEED, COUNT = "https://mtillmann.blog/feed.rss", 5
START, END = "<!-- latest:start -->", "<!-- latest:end -->"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "readme-updater"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def entry(title, url, note):
    title = " ".join(title.split())
    if len(title) > 120:
        title = title[:119].rstrip() + "…"
    return f'<li><a href="{html.escape(url)}">{html.escape(title)}</a><br><sub>{html.escape(note)}</sub></li>'


def posts():
    items = ET.fromstring(get(FEED)).findall("./channel/item")
    rows = [(parsedate_to_datetime(i.findtext("pubDate")), i.findtext("title"), i.findtext("link")) for i in items]
    rows.sort(key=lambda r: r[0], reverse=True)
    return [entry(t, u, f"{d:%Y-%m-%d}") for d, t, u in rows[:COUNT]]


rows = posts()
if not rows:
    raise SystemExit("no posts found in the feed")
block = "<h3>Latest blog posts</h3>\n<ul>\n" + "\n".join(rows) + "\n</ul>"
readme = open("README.md", encoding="utf-8").read()
new, n = re.subn(re.escape(START) + ".*?" + re.escape(END), lambda _: f"{START}\n{block}\n{END}", readme, flags=re.S)
if n != 1:
    raise SystemExit("markers missing in README.md")
open("README.md", "w", encoding="utf-8").write(new)
