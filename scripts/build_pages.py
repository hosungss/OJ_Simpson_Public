"""GitHub Pages 배포용 정적 산출물을 _site 디렉터리에 생성한다."""

from __future__ import annotations

import json
import shutil
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
WEB_SOURCE = PROJECT_ROOT / "web"
KNOWLEDGE_SOURCE = PROJECT_ROOT / "rag" / "knowledge_base.json"
OUTPUT_DIR = PROJECT_ROOT / "_site"


def validate_sources() -> int:
    required_web_files = (
        WEB_SOURCE / "index.html",
        WEB_SOURCE / "styles.css",
        WEB_SOURCE / "app.mjs",
        WEB_SOURCE / "rag-engine.mjs",
    )
    missing = [path for path in required_web_files if not path.is_file()]
    if missing:
        formatted = ", ".join(str(path.relative_to(PROJECT_ROOT)) for path in missing)
        raise FileNotFoundError(f"필수 웹 파일이 없습니다: {formatted}")

    with KNOWLEDGE_SOURCE.open("r", encoding="utf-8") as knowledge_file:
        payload = json.load(knowledge_file)

    documents = payload.get("documents")
    if not isinstance(documents, list) or not documents:
        raise ValueError("knowledge_base.json에 documents가 없거나 비어 있습니다.")

    required_fields = {"id", "stage", "kind", "title", "content", "answer", "source"}
    for index, document in enumerate(documents, start=1):
        missing_fields = required_fields.difference(document)
        if missing_fields:
            fields = ", ".join(sorted(missing_fields))
            raise ValueError(f"지식 문서 {index}에 필드가 없습니다: {fields}")
    return len(documents)


def build() -> int:
    document_count = validate_sources()

    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)
    shutil.copytree(WEB_SOURCE, OUTPUT_DIR)

    data_dir = OUTPUT_DIR / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(KNOWLEDGE_SOURCE, data_dir / "knowledge_base.json")
    (OUTPUT_DIR / ".nojekyll").write_text("", encoding="utf-8")

    return document_count


def main() -> None:
    document_count = build()
    print(f"GitHub Pages build complete: {document_count} knowledge chunks")
    print(f"Output: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
