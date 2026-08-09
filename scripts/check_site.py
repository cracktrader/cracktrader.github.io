"""Dependency-free checks for the Cracktrader static site."""

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]


class Parser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.references: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if element_id := values.get("id"):
            if element_id in self.ids:
                raise ValueError(f"duplicate id: {element_id}")
            self.ids.add(element_id)
        if tag in {"a", "link"} and values.get("href"):
            self.references.append(values["href"])
        if tag in {"img", "script", "source"} and values.get("src"):
            self.references.append(values["src"])


def local_target(url: str) -> Path | None:
    parsed = urlparse(url)
    if parsed.scheme or url.startswith(("#", "//", "mailto:")):
        return None
    return ROOT / parsed.path.lstrip("/")


def main() -> None:
    errors: list[str] = []
    for page in ROOT.glob("*.html"):
        parser = Parser()
        parser.feed(page.read_text(encoding="utf-8"))
        for reference in parser.references:
            if reference.startswith("#"):
                if reference[1:] and reference[1:] not in parser.ids:
                    errors.append(f"{page.name}: missing local anchor {reference}")
                continue
            target = local_target(reference)
            if target and target.is_dir():
                target = target / "index.html"
            if target and not target.exists():
                errors.append(f"{page.name}: missing local target {reference}")
    for expected in ("styles.css", "robots.txt", "sitemap.xml", "assets/favicon.svg"):
        if not (ROOT / expected).exists():
            errors.append(f"missing required file: {expected}")
    if errors:
        raise SystemExit("\n".join(errors))
    print("Static site checks passed.")


if __name__ == "__main__":
    main()
