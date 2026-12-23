"""Check the site's files: data, links, line endings and the project log.

Runs with plain Python, no installs:  python .github/scripts/check_files.py
The same file is used in HamilinStar, HamilinGuide, HamilinHub and HamishLacmane.
If you change it in one, copy it to the others. See docs in AGENTS.md ("Pipeline").
"""

import json
import os
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
TEXT_TYPES = {".html", ".css", ".js", ".json", ".md", ".py", ".txt", ".xml", ".yml"}
STATUSES = {"gold", "silver", "bronze", "no_star", "pending"}
problems = []


def problem(where, message):
    problems.append(f"{where}: {message}")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout


class Page(HTMLParser):
    """Collects the ids and links of one page (links built by scripts are not included)."""

    def __init__(self, text):
        super().__init__()
        self.ids, self.links, self.has_title = [], [], False
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.has_title = self.has_title or tag == "title"
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        for name in ("href", "src"):
            if attrs.get(name):
                self.links.append(attrs[name])


def page_file(path):
    """The file GitHub Pages serves for a path, or None if there isn't one."""
    if path.is_dir():
        path = path / "index.html"
    return path if path.is_file() else None


def check_link(where, link, folder, pages):
    parts = urlsplit(link)
    if parts.scheme or parts.netloc:
        return
    path = unquote(parts.path)
    if path:
        target = page_file(ROOT / path.lstrip("/") if path.startswith("/") else folder / path)
    else:
        target = where
    if target is None:
        problem(where.relative_to(ROOT).as_posix(), f"broken link {link}")
    elif parts.fragment and target.suffix == ".html" and parts.fragment not in pages[target.resolve()].ids:
        problem(where.relative_to(ROOT).as_posix(), f"link {link} points at an id that doesn't exist")


def check_pages(files):
    html = [f for f in files if f.suffix == ".html"]
    pages = {f.resolve(): Page(f.read_text(encoding="utf-8")) for f in html}
    for file in html:
        page = pages[file.resolve()]
        if not page.has_title:
            problem(file.relative_to(ROOT).as_posix(), "no <title>")
        for dup in sorted({i for i in page.ids if page.ids.count(i) > 1}):
            problem(file.relative_to(ROOT).as_posix(), f"id '{dup}' is used more than once")
        for link in page.links:
            check_link(file, link, file.parent, pages)
    return pages


def check_sitemap():
    sitemap, cname = ROOT / "sitemap.xml", ROOT / "CNAME"
    if not cname.is_file():
        return problem("CNAME", "missing, so the custom domain would stop working")
    domain = cname.read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"[a-z0-9.-]+\.[a-z]+", domain):
        problem("CNAME", f"'{domain}' is not a domain")
    if sitemap.is_file():
        for url in re.findall(r"<loc>(.*?)</loc>", sitemap.read_text(encoding="utf-8")):
            parts = urlsplit(url)
            if parts.netloc != domain or page_file(ROOT / parts.path.lstrip("/")) is None:
                problem("sitemap.xml", f"{url} is not a page on this site")


def check_data(files, pages):
    for file in (f for f in files if f.parent == ROOT / "data" and f.suffix == ".json"):
        where = file.relative_to(ROOT).as_posix()
        try:
            rows = json.loads(file.read_text(encoding="utf-8"))
        except ValueError as error:
            problem(where, f"not valid JSON ({error})")
            continue
        if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
            problem(where, "should be a list with at least one row")
            continue
        for number, row in enumerate(rows, 1):
            name = row.get("name") or row.get("brand")
            label = f"row {number} ({name})"
            if not name:
                problem(where, f"row {number} has no name")
            if row.keys() != rows[0].keys():
                problem(where, f"{label} has different fields: {sorted(row.keys() ^ rows[0].keys())}")
            if "status" in row and row["status"] not in STATUSES:
                problem(where, f"{label} has unknown status {row['status']!r}")
            categories = row.get("categories") or row.get("guide_categories") or []
            if {"top_picks", "worth_a_try"} <= set(categories):
                problem(where, f"{label} is both a Top Pick and Worth a Try")
            for link in re.findall(r"\]\((/[^)\s]*)\)", row.get("comment") or ""):
                check_link(file, link, ROOT, pages)


def check_line_endings(files):
    for file in files:
        if file.suffix in TEXT_TYPES:
            name = file.relative_to(ROOT).as_posix()
            # Read what is committed (or staged), as Windows may convert the copy on disk.
            if b"\r\n" in git("show", f":{name}"):
                problem(name, "has Windows (CRLF) line endings")


def check_log():
    """PROJECT_LOG.md is append-only. On a pull request, HEAD^1 is the branch being merged into."""
    if os.environ.get("GITHUB_EVENT_NAME") != "pull_request":
        return
    changed = git("diff", "--numstat", "HEAD^1", "HEAD", "--", "PROJECT_LOG.md").split()
    if changed and changed[1] != b"0":
        problem("PROJECT_LOG.md", f"{int(changed[1])} existing line(s) changed or removed, but the log is append-only")


def main():
    files = [ROOT / name for name in git("ls-files", "-z").decode().split("\0") if name]
    files = [f for f in files if f.is_file()]
    pages = check_pages(files)
    check_sitemap()
    check_data(files, pages)
    check_line_endings(files)
    check_log()
    for item in problems:
        print(f"::error::{item}" if os.environ.get("GITHUB_ACTIONS") else f"PROBLEM  {item}")
    print(f"Checked {len(files)} files: {len(problems)} problem(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
