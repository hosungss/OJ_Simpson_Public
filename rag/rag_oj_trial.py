"""O.J. Simpson 온톨로지 1~5단계를 질의하는 의존성 없는 로컬 RAG.

검색 단계는 한국어/영문 키워드와 문자 n-gram을 결합한 BM25를 사용한다.
생성 단계는 검색된 지식의 사전 작성된 근거 답변을 조합하므로 외부 API 키가
없어도 실행할 수 있다. 답변에는 단계, 지식 유형, 원본 코드 위치를 표시한다.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_KNOWLEDGE_BASE = BASE_DIR / "knowledge_base.json"


QUERY_ALIASES: dict[str, tuple[str, ...]] = {
    "온톨로지": ("ontology", "onto", "tbox", "abox"),
    "아이알아이": ("iri", "uri", "onto_iri", "namespace"),
    "클래스": ("class", "tbox", "계층", "상속"),
    "피고인": ("defendant",),
    "피해자": ("victim",),
    "형사": ("detective", "mark_fuhrman"),
    "증거": ("evidence", "bloody_gloves"),
    "재판": ("legalcase", "criminal_trial"),
    "배우자": ("marriedto", "결혼", "혼인", "대칭"),
    "결혼": ("marriedto", "배우자", "대칭", "symmetricproperty"),
    "대칭": ("marriedto", "symmetricproperty", "역방향"),
    "선행": ("precededby", "추이", "transitiveproperty"),
    "추이": ("precededby", "transitiveproperty", "연쇄"),
    "혈흔": ("hasbloodatscene", "blood", "true"),
    "오염": ("hascontamination", "high", "bloody_gloves"),
    "위증": ("hasperjury", "perjury", "mark_fuhrman"),
    "용의자": ("issuspectin", "r1", "murder_1994"),
    "합리적의심": ("hasreasonabledoubt", "r4", "significant"),
    "합리적 의심": ("hasreasonabledoubt", "r4", "significant"),
    "규칙": ("swrl", "imp", "전제", "결론"),
    "추론": ("reasoner", "inferred", "도출"),
    "추론 사실": ("inferred", "provenance", "도출된 값"),
    "명시": ("asserted", "abox", "직접 입력", "provenance"),
    "차이": ("구분", "provenance", "asserted", "inferred"),
    "직접입력": ("asserted", "abox", "명시 사실"),
    "직접 입력": ("asserted", "abox", "명시 사실"),
    "심슨": ("oj_simpson", "defendant"),
    "니콜": ("nicole_brown", "victim"),
    "퍼먼": ("mark_fuhrman", "detective"),
    "장갑": ("bloody_gloves", "evidence"),
}


@dataclass(frozen=True)
class KnowledgeChunk:
    """검색과 답변 생성에 사용하는 하나의 지식 단위."""

    chunk_id: str
    stage: int
    kind: str
    title: str
    content: str
    answer: str
    keywords: tuple[str, ...]
    source: str

    @property
    def searchable_text(self) -> str:
        return " ".join(
            (self.title, self.content, self.answer, " ".join(self.keywords))
        )


@dataclass(frozen=True)
class SearchResult:
    """검색 점수와 해당 지식 단위를 함께 보관한다."""

    chunk: KnowledgeChunk
    score: float


def normalize_text(text: str) -> str:
    """식별자와 한국어 문장을 함께 검색할 수 있도록 정규화한다."""

    normalized = text.casefold().replace("-", "_")
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized.strip()


def base_terms(text: str) -> list[str]:
    """한국어, 영문, 숫자, 밑줄 식별자를 토큰으로 분리한다."""

    return re.findall(r"[가-힣a-z0-9_]+", normalize_text(text))


def char_ngrams(term: str, sizes: tuple[int, ...] = (2, 3)) -> Iterable[str]:
    """조사가 붙은 한국어 질문과 긴 온톨로지 식별자의 부분 일치를 돕는다."""

    compact = term.replace("_", "")
    for size in sizes:
        if len(compact) < size:
            continue
        for index in range(len(compact) - size + 1):
            yield f"ng{size}:{compact[index:index + size]}"


def tokenize(text: str, *, expand_aliases: bool = False) -> list[str]:
    """BM25 검색용 단어 및 문자 n-gram 토큰을 만든다."""

    normalized = normalize_text(text)
    terms = base_terms(normalized)

    if expand_aliases:
        for phrase, aliases in QUERY_ALIASES.items():
            if normalize_text(phrase) in normalized:
                for alias in aliases:
                    terms.extend(base_terms(alias))

    tokens = list(terms)
    for term in terms:
        tokens.extend(char_ngrams(term))
    return tokens


def load_knowledge_base(path: Path = DEFAULT_KNOWLEDGE_BASE) -> list[KnowledgeChunk]:
    """JSON 지식 베이스를 읽고 검색 가능한 지식 단위로 변환한다."""

    with path.open("r", encoding="utf-8") as knowledge_file:
        payload = json.load(knowledge_file)

    chunks = []
    for document in payload["documents"]:
        chunks.append(
            KnowledgeChunk(
                chunk_id=document["id"],
                stage=int(document["stage"]),
                kind=document["kind"],
                title=document["title"],
                content=document["content"],
                answer=document["answer"],
                keywords=tuple(document.get("keywords", ())),
                source=document["source"],
            )
        )
    return chunks


class LocalOntologyRAG:
    """작은 온톨로지 학습 자료에 적합한 메모리 내 BM25 RAG."""

    def __init__(self, chunks: list[KnowledgeChunk]) -> None:
        if not chunks:
            raise ValueError("지식 베이스에 문서가 없습니다.")

        self.chunks = chunks
        self.document_tokens = [
            tokenize(chunk.searchable_text) for chunk in self.chunks
        ]
        self.term_frequencies = [Counter(tokens) for tokens in self.document_tokens]
        self.document_lengths = [len(tokens) for tokens in self.document_tokens]
        self.average_document_length = sum(self.document_lengths) / len(chunks)

        document_frequency: Counter[str] = Counter()
        for tokens in self.document_tokens:
            document_frequency.update(set(tokens))
        self.document_frequency = document_frequency

    def _idf(self, token: str) -> float:
        document_count = len(self.chunks)
        frequency = self.document_frequency.get(token, 0)
        return math.log(1.0 + (document_count - frequency + 0.5) / (frequency + 0.5))

    @staticmethod
    def _requested_stage(query: str) -> int | None:
        match = re.search(r"(?:^|\s)([1-5])\s*단계", normalize_text(query))
        return int(match.group(1)) if match else None

    def retrieve(self, query: str, top_k: int = 4) -> list[SearchResult]:
        """질문과 가장 관련된 지식을 BM25와 메타데이터 보너스로 검색한다."""

        query_tokens = Counter(tokenize(query, expand_aliases=True))
        requested_stage = self._requested_stage(query)
        normalized_query = normalize_text(query)
        k1 = 1.5
        b = 0.75
        results: list[SearchResult] = []

        for index, chunk in enumerate(self.chunks):
            frequencies = self.term_frequencies[index]
            document_length = self.document_lengths[index]
            score = 0.0

            for token, query_frequency in query_tokens.items():
                term_frequency = frequencies.get(token, 0)
                if term_frequency == 0:
                    continue
                denominator = term_frequency + k1 * (
                    1.0 - b + b * document_length / self.average_document_length
                )
                score += (
                    self._idf(token)
                    * (term_frequency * (k1 + 1.0) / denominator)
                    * min(query_frequency, 2)
                )

            if requested_stage is not None:
                if chunk.stage == requested_stage:
                    score += 5.0
                elif chunk.stage not in (0, requested_stage):
                    score *= 0.45

            for keyword in chunk.keywords:
                normalized_keyword = normalize_text(keyword)
                if len(normalized_keyword) >= 2 and normalized_keyword in normalized_query:
                    score += 3.0

            if score > 0:
                results.append(SearchResult(chunk=chunk, score=score))

        results.sort(key=lambda result: result.score, reverse=True)
        return results[: max(1, top_k)]

    def answer(self, query: str, top_k: int = 4) -> str:
        """검색된 핵심 지식으로 답변과 코드 근거를 생성한다."""

        results = self.retrieve(query, top_k=top_k)
        if not results:
            return (
                "관련 근거를 찾지 못했습니다. 클래스명, 속성명, 개체명 또는 "
                "1~5단계 번호를 포함해 질문해 주세요."
            )

        primary = results[0].chunk
        lines = ["답변:", primary.answer, "", "검색 근거:"]

        for rank, result in enumerate(results, start=1):
            chunk = result.chunk
            stage_label = f"{chunk.stage}단계" if chunk.stage else "공통"
            lines.append(
                f"{rank}. [{stage_label} · {chunk.kind}] {chunk.title}"
            )
            lines.append(f"   {chunk.content}")
            lines.append(f"   출처: {chunk.source} | 관련도: {result.score:.2f}")

        return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="O.J. Simpson 온톨로지 1~5단계 로컬 RAG 질의 도구"
    )
    parser.add_argument("-q", "--question", help="한 번 질문하고 종료합니다.")
    parser.add_argument(
        "-k",
        "--top-k",
        type=int,
        default=4,
        help="답변에 표시할 검색 근거 수(기본값: 4)",
    )
    parser.add_argument(
        "--knowledge-base",
        type=Path,
        default=DEFAULT_KNOWLEDGE_BASE,
        help="사용할 knowledge_base.json 경로",
    )
    return parser


def interactive_chat(rag: LocalOntologyRAG, top_k: int) -> None:
    """VS Code 터미널에서 반복 질문할 수 있는 대화형 루프."""

    print("O.J. Simpson 온톨로지 RAG")
    print("1~5단계의 클래스, 속성, 개체, 규칙, 추론 결과를 질문하세요.")
    print("종료하려면 :quit 또는 :q를 입력하세요.\n")

    while True:
        try:
            question = input("질문> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n종료합니다.")
            return

        if not question:
            continue
        if question.casefold() in {":q", ":quit", "quit", "exit"}:
            print("종료합니다.")
            return

        print(rag.answer(question, top_k=top_k))
        print()


def main() -> int:
    args = build_parser().parse_args()

    if args.top_k < 1:
        print("--top-k는 1 이상이어야 합니다.", file=sys.stderr)
        return 2

    try:
        chunks = load_knowledge_base(args.knowledge_base)
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        print(f"지식 베이스를 읽을 수 없습니다: {error}", file=sys.stderr)
        return 1

    rag = LocalOntologyRAG(chunks)
    if args.question:
        print(rag.answer(args.question, top_k=args.top_k))
    else:
        interactive_chat(rag, top_k=args.top_k)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
