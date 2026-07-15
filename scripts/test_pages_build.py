"""GitHub Pages 정적 산출물의 구조와 내부 자산을 검증한다."""

from __future__ import annotations

import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SITE_DIR = PROJECT_ROOT / "_site"


class SiteHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: list[str] = []
        self.local_assets: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        element_id = attributes.get("id")
        if element_id:
            self.ids.append(element_id)

        for attribute in ("href", "src"):
            value = attributes.get(attribute)
            if not value or value.startswith(("#", "mailto:", "tel:")):
                continue
            parsed = urlparse(value)
            if not parsed.scheme and not parsed.netloc:
                self.local_assets.append(parsed.path)


def main() -> None:
    index_path = SITE_DIR / "index.html"
    knowledge_path = SITE_DIR / "data" / "knowledge_base.json"
    required_files = (
        index_path,
        SITE_DIR / "styles.css",
        SITE_DIR / "app.mjs",
        SITE_DIR / "rag-engine.mjs",
        knowledge_path,
        SITE_DIR / ".nojekyll",
    )

    missing_files = [path for path in required_files if not path.is_file()]
    if missing_files:
        missing = ", ".join(str(path.relative_to(PROJECT_ROOT)) for path in missing_files)
        raise AssertionError(f"배포 산출물에 파일이 없습니다: {missing}")

    parser = SiteHTMLParser()
    parser.feed(index_path.read_text(encoding="utf-8"))

    duplicate_ids = sorted({element_id for element_id in parser.ids if parser.ids.count(element_id) > 1})
    if duplicate_ids:
        raise AssertionError(f"HTML id가 중복되었습니다: {', '.join(duplicate_ids)}")

    missing_assets = []
    for asset in parser.local_assets:
        normalized = asset.removeprefix("./")
        if normalized and not (SITE_DIR / normalized).is_file():
            missing_assets.append(asset)
    if missing_assets:
        raise AssertionError(f"HTML 내부 자산이 없습니다: {', '.join(missing_assets)}")

    with knowledge_path.open("r", encoding="utf-8") as knowledge_file:
        payload = json.load(knowledge_file)
    document_count = len(payload["documents"])
    if document_count < 15:
        raise AssertionError(f"지식 단위가 예상보다 적습니다: {document_count}")

    print(
        "GitHub Pages artifact tests passed: "
        f"{len(parser.ids)} unique ids, {len(parser.local_assets)} local assets, "
        f"{document_count} knowledge chunks"
    )


if __name__ == "__main__":
    main()
