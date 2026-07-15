/**
 * O.J. Simpson 온톨로지 지식 베이스용 의존성 없는 BM25 검색 엔진.
 * Python CLI의 검색 방식을 브라우저에서 동일하게 사용할 수 있도록 옮겼다.
 */

const QUERY_ALIASES = new Map([
  ["온톨로지", ["ontology", "onto", "tbox", "abox"]],
  ["아이알아이", ["iri", "uri", "onto_iri", "namespace"]],
  ["클래스", ["class", "tbox", "계층", "상속"]],
  ["피고인", ["defendant"]],
  ["피해자", ["victim"]],
  ["형사", ["detective", "mark_fuhrman"]],
  ["증거", ["evidence", "bloody_gloves"]],
  ["재판", ["legalcase", "criminal_trial"]],
  ["배우자", ["marriedto", "결혼", "혼인", "대칭"]],
  ["결혼", ["marriedto", "배우자", "대칭", "symmetricproperty"]],
  ["대칭", ["marriedto", "symmetricproperty", "역방향"]],
  ["선행", ["precededby", "추이", "transitiveproperty"]],
  ["추이", ["precededby", "transitiveproperty", "연쇄"]],
  ["혈흔", ["hasbloodatscene", "blood", "true"]],
  ["오염", ["hascontamination", "high", "bloody_gloves"]],
  ["위증", ["hasperjury", "perjury", "mark_fuhrman"]],
  ["용의자", ["issuspectin", "r1", "murder_1994"]],
  ["합리적의심", ["hasreasonabledoubt", "r4", "significant"]],
  ["합리적 의심", ["hasreasonabledoubt", "r4", "significant"]],
  ["규칙", ["swrl", "imp", "전제", "결론"]],
  ["추론", ["reasoner", "inferred", "도출"]],
  ["추론 사실", ["inferred", "provenance", "도출된 값"]],
  ["명시", ["asserted", "abox", "직접 입력", "provenance"]],
  ["차이", ["구분", "provenance", "asserted", "inferred"]],
  ["직접입력", ["asserted", "abox", "명시 사실"]],
  ["직접 입력", ["asserted", "abox", "명시 사실"]],
  ["심슨", ["oj_simpson", "defendant"]],
  ["니콜", ["nicole_brown", "victim"]],
  ["퍼먼", ["mark_fuhrman", "detective"]],
  ["장갑", ["bloody_gloves", "evidence"]],
]);

export function normalizeText(text) {
  return String(text)
    .toLocaleLowerCase("ko-KR")
    .replaceAll("-", "_")
    .replace(/\s+/g, " ")
    .trim();
}

function baseTerms(text) {
  return normalizeText(text).match(/[가-힣a-z0-9_]+/g) ?? [];
}

function charNgrams(term, sizes = [2, 3]) {
  const compact = term.replaceAll("_", "");
  const grams = [];

  for (const size of sizes) {
    if (compact.length < size) continue;
    for (let index = 0; index <= compact.length - size; index += 1) {
      grams.push(`ng${size}:${compact.slice(index, index + size)}`);
    }
  }
  return grams;
}

export function tokenize(text, { expandAliases = false } = {}) {
  const normalized = normalizeText(text);
  const terms = baseTerms(normalized);

  if (expandAliases) {
    for (const [phrase, aliases] of QUERY_ALIASES.entries()) {
      if (!normalized.includes(normalizeText(phrase))) continue;
      for (const alias of aliases) terms.push(...baseTerms(alias));
    }
  }

  const tokens = [...terms];
  for (const term of terms) tokens.push(...charNgrams(term));
  return tokens;
}

function countTokens(tokens) {
  const counts = new Map();
  for (const token of tokens) counts.set(token, (counts.get(token) ?? 0) + 1);
  return counts;
}

function searchableText(chunk) {
  return [
    chunk.title,
    chunk.content,
    chunk.answer,
    ...(chunk.keywords ?? []),
  ].join(" ");
}

function requestedStage(query) {
  const match = normalizeText(query).match(/(?:^|\s)([1-5])\s*단계/);
  return match ? Number(match[1]) : null;
}

export class LocalOntologyRAG {
  constructor(documents) {
    if (!Array.isArray(documents) || documents.length === 0) {
      throw new Error("지식 베이스에 검색할 문서가 없습니다.");
    }

    this.chunks = documents.map((document) => ({
      ...document,
      stage: Number(document.stage),
      keywords: Array.isArray(document.keywords) ? document.keywords : [],
    }));
    this.documentTokens = this.chunks.map((chunk) => tokenize(searchableText(chunk)));
    this.termFrequencies = this.documentTokens.map(countTokens);
    this.documentLengths = this.documentTokens.map((tokens) => tokens.length);
    this.averageDocumentLength =
      this.documentLengths.reduce((sum, length) => sum + length, 0) / this.chunks.length;

    this.documentFrequency = new Map();
    for (const tokens of this.documentTokens) {
      for (const token of new Set(tokens)) {
        this.documentFrequency.set(token, (this.documentFrequency.get(token) ?? 0) + 1);
      }
    }
  }

  idf(token) {
    const documentCount = this.chunks.length;
    const frequency = this.documentFrequency.get(token) ?? 0;
    return Math.log(1 + (documentCount - frequency + 0.5) / (frequency + 0.5));
  }

  retrieve(query, { topK = 4, stageFilter = null } = {}) {
    const cleanQuery = normalizeText(query);
    if (!cleanQuery) return [];

    const queryTokens = countTokens(tokenize(cleanQuery, { expandAliases: true }));
    const stageInQuestion = requestedStage(cleanQuery);
    const k1 = 1.5;
    const b = 0.75;
    const results = [];

    this.chunks.forEach((chunk, index) => {
      if (stageFilter !== null && chunk.stage !== 0 && chunk.stage !== stageFilter) return;

      const frequencies = this.termFrequencies[index];
      const documentLength = this.documentLengths[index];
      let score = 0;

      for (const [token, queryFrequency] of queryTokens.entries()) {
        const termFrequency = frequencies.get(token) ?? 0;
        if (termFrequency === 0) continue;

        const denominator =
          termFrequency +
          k1 * (1 - b + (b * documentLength) / this.averageDocumentLength);
        score +=
          this.idf(token) *
          ((termFrequency * (k1 + 1)) / denominator) *
          Math.min(queryFrequency, 2);
      }

      if (stageInQuestion !== null) {
        if (chunk.stage === stageInQuestion) score += 5;
        else if (chunk.stage !== 0) score *= 0.45;
      }

      for (const keyword of chunk.keywords) {
        const normalizedKeyword = normalizeText(keyword);
        if (normalizedKeyword.length >= 2 && cleanQuery.includes(normalizedKeyword)) {
          score += 3;
        }
      }

      if (score > 0) results.push({ chunk, score });
    });

    return results.sort((left, right) => right.score - left.score).slice(0, Math.max(1, topK));
  }

  answer(query, options = {}) {
    const results = this.retrieve(query, options);
    if (results.length === 0) return null;
    return {
      answer: results[0].chunk.answer,
      primary: results[0].chunk,
      results,
    };
  }
}
