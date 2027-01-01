"""Writes the latest blog posts and public commits into README.md (standard library only)."""
import html, json, os, re, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime

USER, FEED, COUNT = "Mtillmann", "https://mtillmann.blog/feed.rss", 5
START, END = "<!-- latest:start -->", "<!-- latest:end -->"


def get(url, **headers):
    req = urllib.request.Request(url, headers={"User-Agent": "readme-updater", **headers})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def entry(title, url, note):
    title = " ".join(title.split())
    if len(title) > 70:
        title = title[:69].rstrip() + "…"
    return f'<li><a href="{html.escape(url)}">{html.escape(title)}</a><br><sub>{html.escape(note)}</sub></li>'


def posts():
    items = ET.fromstring(get(FEED)).findall("./channel/item")
    rows = [(parsedate_to_datetime(i.findtext("pubDate")), i.findtext("title"), i.findtext("link")) for i in items]
    rows.sort(key=lambda r: r[0], reverse=True)
    return [entry(t, u, f"{d:%Y-%m-%d}") for d, t, u in rows[:COUNT]]


def commits():
    q = urllib.parse.urlencode({
        "q": f"author:{USER} is:public merge:false -repo:{USER}/{USER}",
        "sort": "author-date", "order": "desc", "per_page": 30,
    })
    headers = {"Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    items = json.loads(get("https://api.github.com/search/commits?" + q, **headers))["items"]
    rows = []
    for i in items:
        if i["repository"]["private"]:
            continue
        date = datetime.fromisoformat(i["commit"]["author"]["date"])
        rows.append(entry(i["commit"]["message"].split("\n")[0], i["html_url"], f'{i["repository"]["name"]} · {date:%Y-%m-%d}'))
    return rows[:COUNT]


def column(title, rows):
    if not rows:
        raise SystemExit(f"nothing found for: {title}")
    return f'<td width="50%" valign="top">\n<h3>{title}</h3>\n<ul>\n' + "\n".join(rows) + "\n</ul>\n</td>"


table = "<table>\n<tr>\n" + column("Latest posts", posts()) + "\n" + column("Latest commits", commits()) + "\n</tr>\n</table>"
readme = open("README.md", encoding="utf-8").read()
new, n = re.subn(re.escape(START) + ".*?" + re.escape(END), lambda _: f"{START}\n{table}\n{END}", readme, flags=re.S)
if n != 1:
    raise SystemExit("markers missing in README.md")
open("README.md", "w", encoding="utf-8").write(new)
