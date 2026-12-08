#!/usr/bin/env python3
"""Compare the public article text of six wallet help pages. Python 3.8+."""

import argparse
import difflib
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from html.parser import HTMLParser
from http.client import HTTPException
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


# Last field picks a useful sentence from each article, independently of its layout.
SOURCES = (
    ("MetaMask setup", "https://support.metamask.com/start/creating-a-new-wallet",
     "12-word phrase"),
    ("MetaMask receive", "https://support.metamask.com/configure/wallet/how-to-copy-your-metamask-account-public-address-/",
     "visible by default"),
    ("Phantom setup", "https://help.phantom.com/articles/45135465489555",
     "I saved my Recovery Phrase"),
    ("Phantom receive", "https://help.phantom.com/articles/28355153389075",
     "EVM networks share"),
    ("Rabby setup", "https://support.rabby.io/en/articles/14120234-getting-started-with-rabby-extension",
     "Back up Seed phrase now"),
    ("Rabby receive", "https://support.rabby.io/en/articles/14124078-how-to-receive-tokens",
     "wallet's QR code"),
)


class ArticleParser(HTMLParser):
    """Keep visible prose inside article, including list steps with optional end tags."""

    excluded = {"aside", "button", "footer", "nav", "noscript", "script", "style", "svg"}
    boundaries = {"article", "br", "div", "li", "ol", "p", "section", "summary", "ul",
                  "h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_article = False
        self.skipping = []
        self.parts = []
        self.lines = []

    def flush(self):
        line = " ".join("".join(self.parts).replace("\u200b", "").split()).strip()
        if line and line != "#":
            self.lines.append(line)
        self.parts.clear()

    def handle_starttag(self, tag, attrs):
        if tag == "article":
            self.in_article = True
        if not self.in_article:
            return
        if tag in self.excluded:
            self.skipping.append(tag)
        if not self.skipping and tag in self.boundaries:
            self.flush()

    def handle_endtag(self, tag):
        if not self.in_article:
            return
        if self.skipping:
            if tag == self.skipping[-1]:
                self.skipping.pop()
            return
        if tag in self.boundaries:
            self.flush()
        if tag == "article":
            self.in_article = False

    def handle_data(self, data):
        if self.in_article and not self.skipping:
            self.parts.append(data)


class SameSiteRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if target.scheme != "https" or target.netloc != urlsplit(req.full_url).netloc:
            raise ValueError("article redirected away from its official HTTPS host")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_lines(url):
    request = Request(url, headers={"User-Agent": "LightUpWalletDocs/1.0",
                                    "Accept-Language": "en"})
    with build_opener(SameSiteRedirect()).open(request, timeout=15) as response:
        if response.headers.get_content_type() != "text/html":
            raise ValueError("expected an HTML article")
        body = response.read(3_000_001)
        if len(body) > 3_000_000:
            raise ValueError("article exceeded the 3 MB limit")
        parser = ArticleParser()
        parser.feed(body.decode(response.headers.get_content_charset() or "utf-8"))
        parser.close()
        if len(parser.lines) < 4 or sum(map(len, parser.lines)) < 140:
            raise ValueError("article text missing or too short to compare")
        return parser.lines


def read_state(path):
    if not path.exists():
        return {}
    state = json.loads(path.read_text(encoding="utf-8"))
    allowed_urls = {url for _, url, _ in SOURCES}
    if not isinstance(state, dict) or not set(state).issubset(allowed_urls):
        raise ValueError("expected a wallet-checker state object")
    for record in state.values():
        if not (isinstance(record, dict) and isinstance(record.get("checked_utc"), str)
                and isinstance(record.get("lines"), list) and record["lines"]
                and all(isinstance(s, str) for s in record["lines"])):
            raise ValueError("invalid saved article record")
    return state


def save_state(path, state):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp_path = Path(f.name)
    try:
        temp_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
        os.replace(temp_path, path)
    finally:
        if temp_path.exists():
            temp_path.unlink()


def snippet(lines, phrase):
    text = next((line for line in lines if phrase.casefold() in line.casefold()),
                next((line for line in lines if len(line) >= 35), lines[0]))
    clipped = " ".join(text.split()[:24])
    return clipped + "…" if len(clipped) < len(text) else clipped


def report_change(old, new):
    # Show one edit plus its direction. The state retains the complete article text.
    for op, i, j, k, m in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if op != "equal":
            if i < j:
                print("  Previous:", snippet(old[i:j], ""))
            if k < m:
                print("  Current: ", snippet(new[k:m], ""))
            return


def check(state, checked_utc, fetch=fetch_lines):
    failures = 0
    for name, url, phrase in SOURCES:
        previous = state.get(url)
        try:
            current = fetch(url)
        except (HTTPException, OSError, ValueError, LookupError) as exc:
            failures += 1
            print(f"[unavailable] {name}\n  Source: {url}\n  Reason: {exc}")
            if previous:
                print(f"  Last verified {previous['checked_utc']}: "
                      f"{snippet(previous['lines'], phrase)}")
            continue
        status = "new" if previous is None else "unchanged"
        if previous and current != previous["lines"]:
            status = "changed"
        print(f"[{status}] {name}\n  Source: {url}\n  Evidence: {snippet(current, phrase)}")
        if status == "changed":
            report_change(previous["lines"], current)
        state[url] = {"checked_utc": checked_utc, "lines": current}
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", required=True, type=Path,
                        help="local JSON file for the last successful text of each article")
    args = parser.parse_args()
    checked = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    print("Checked", checked)
    try:
        state = read_state(args.state)
        failures = check(state, checked)
        if failures < len(SOURCES):
            save_state(args.state, state)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"State file error: {exc}\n")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
