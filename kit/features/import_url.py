"""Add a web page to the library from its address."""

import hashlib
import re
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

from kit import html
from kit.core import library, store

TITLE = "Import"
ORDER = 45

MAX_BYTES = 2_000_000
TIMEOUT = 10
_SKIP = {"script", "style", "noscript", "template", "head"}
_BLOCK = {"p", "div", "br", "li", "ul", "ol", "tr", "section", "article", "blockquote", "pre",
          "h1", "h2", "h3", "h4", "h5", "h6"}


class _Extractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.parts: list[str] = []
        self._skip = 0
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self._in_title = True
        elif tag in _SKIP:
            self._skip += 1
        elif tag in _BLOCK:
            self.parts.append("\n\n" if tag != "br" else "\n")

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag in _SKIP:
            self._skip = max(0, self._skip - 1)
        elif tag in _BLOCK:
            self.parts.append("\n\n")

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip:
            self.parts.append(data)


def extract(source: str) -> tuple[str, str]:
    """Return (title, text) from HTML: tags removed, title kept."""
    parser = _Extractor()
    parser.feed(source)
    parser.close()
    title = " ".join(parser.title.split())
    lines = (" ".join(line.split()) for line in "".join(parser.parts).splitlines())
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    return title, text


def fetch(url: str) -> str:
    """Download a page as text. Tests replace this function so they do not use the network."""
    with urllib.request.urlopen(url, timeout=TIMEOUT) as response:  # noqa: S310 - scheme checked by the caller
        data = response.read(MAX_BYTES + 1)
        charset = response.headers.get_content_charset() or "utf-8"
    if len(data) > MAX_BYTES:
        raise ValueError("The page is too large.")
    return data.decode(charset, errors="replace")


def import_url(data_dir, library_dir, url: str) -> dict:
    """Fetch a page and add it to the library. On any error the library does not change."""
    url = url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Enter a web address that starts with http:// or https://.")
    try:
        source = fetch(url)
    except Exception as error:
        raise ValueError(f"The page did not load: {error}") from error
    title, text = extract(source)
    if not text:
        raise ValueError("The page has no text to add.")
    title = title or parsed.netloc
    name = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    folder = Path(library_dir) / "imported"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.md"
    path.write_text(f"# {title}\n\nSource: {url}\n\n{text}\n", encoding="utf-8")
    document = library.add(data_dir, path)
    imports = store.load(data_dir, "import-url", {"imports": []})
    imports["imports"] = [i for i in imports["imports"] if i.get("url") != url]
    imports["imports"].append({"url": url, "document_id": document["id"], "title": title})
    store.save(data_dir, "import-url", imports)
    return document


def handle(request):
    message = ""
    if request.method == "POST":
        try:
            document = import_url(request.config.data_dir, request.config.library_dir, request.form.get("url", ""))
            count = len(document["passages"])
            message = (
                f'<div class="card"><p>Added <strong>{html.escape(document["title"])}</strong> '
                f"with {count} passage{'s' if count != 1 else ''}.</p></div>"
            )
        except Exception as error:
            message = f'<p class="error">{html.escape(str(error))}</p>'
    body = (
        '<form method="post">'
        '<input type="text" name="url" placeholder="https://example.com/page" aria-label="Web address">'
        '<button type="submit">Add</button>'
        "</form>"
        f"{message}"
    )
    return html.page(request, "Import", body)
