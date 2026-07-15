"""교수님 공유용 GitHub 업로드 ZIP 패키지를 생성한다."""

from __future__ import annotations

import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_ROOT_NAME = "oj-ontology-rag-github"
OUTPUT_DIR = PROJECT_ROOT / "dist"
OUTPUT_PATH = OUTPUT_DIR / f"{PACKAGE_ROOT_NAME}.zip"

PACKAGE_FILES = (
    Path(".github/workflows/pages.yml"),
    Path(".gitignore"),
    Path("README.md"),
    Path("UPLOAD_GUIDE_KO.md"),
    Path("docs/PROJECT_OVERVIEW_KO.md"),
    Path("rag/README.md"),
    Path("rag/knowledge_base.json"),
    Path("rag/rag_oj_trial.py"),
    Path("rag/test_rag_oj_trial.py"),
    Path("scripts/build_pages.py"),
    Path("scripts/package_github.py"),
    Path("scripts/test_pages_build.py"),
    Path("scripts/test_web_rag.mjs"),
    Path("web/app.mjs"),
    Path("web/index.html"),
    Path("web/rag-engine.mjs"),
    Path("web/styles.css"),
    Path("work/oj_tbox_classes.py"),
)


def file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source_file:
        for block in iter(lambda: source_file.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_files() -> list[tuple[Path, Path]]:
    resolved_files = []
    missing_files = []

    for relative_path in PACKAGE_FILES:
        source_path = PROJECT_ROOT / relative_path
        if not source_path.is_file():
            missing_files.append(relative_path)
        else:
            resolved_files.append((relative_path, source_path))

    if missing_files:
        missing = ", ".join(str(path) for path in missing_files)
        raise FileNotFoundError(f"패키지 필수 파일이 없습니다: {missing}")

    return resolved_files


def manifest_text(files: list[tuple[Path, Path]]) -> str:
    lines = [
        "# GitHub 업로드 패키지 파일 목록",
        "",
        "이 파일은 패키지 생성 시 자동으로 작성되었습니다.",
        "PDF, 임시 렌더링 이미지, 캐시, `.env`, API 키는 포함하지 않습니다.",
        "",
        "| 파일 | 크기(bytes) | SHA-256 |",
        "|---|---:|---|",
    ]

    for relative_path, source_path in files:
        lines.append(
            f"| `{relative_path.as_posix()}` | {source_path.stat().st_size} | "
            f"`{file_digest(source_path)}` |"
        )

    lines.extend(
        [
            "",
            f"총 파일 수: {len(files)}개",
            "",
            "GitHub 업로드 방법은 `UPLOAD_GUIDE_KO.md`를 확인하세요.",
            "",
        ]
    )
    return "\n".join(lines)


def build_package() -> Path:
    files = validate_files()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if OUTPUT_PATH.exists():
        OUTPUT_PATH.unlink()

    with ZipFile(OUTPUT_PATH, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for relative_path, source_path in files:
            archive.write(
                source_path,
                arcname=(Path(PACKAGE_ROOT_NAME) / relative_path).as_posix(),
            )

        archive.writestr(
            (Path(PACKAGE_ROOT_NAME) / "PACKAGE_MANIFEST.md").as_posix(),
            manifest_text(files),
        )

    return OUTPUT_PATH


def main() -> None:
    output_path = build_package()
    print(f"GitHub upload package created: {output_path}")
    print(f"Size: {output_path.stat().st_size} bytes")


if __name__ == "__main__":
    main()

