import { LocalOntologyRAG } from "./rag-engine.mjs";

const DATA_URL = "./data/knowledge_base.json";

const KIND_LABELS = {
  overview: "전체 흐름",
  ontology_setup: "온톨로지 설정",
  tbox_class: "TBox 클래스",
  tbox_object_property: "객체 속성",
  tbox_data_property: "데이터 속성",
  abox_individual: "ABox 개체",
  abox_asserted_fact: "명시 사실",
  swrl_rule: "SWRL 규칙",
  reasoner: "추론기",
  inferred_fact: "추론 사실",
  reasoner_constraint: "추론기 제약",
  provenance: "지식 출처",
};

const PROVENANCE = {
  asserted: {
    label: "명시 지식",
    className: "kind-asserted",
    description: "ABox에 직접 입력한 관측·사건 사실을 근거로 한 답변입니다.",
  },
  inferred: {
    label: "추론 지식",
    className: "kind-inferred",
    description: "속성 특성, SWRL 규칙 또는 reasoner 실행 결과가 포함된 답변입니다.",
  },
  modeled: {
    label: "모델 정의",
    className: "",
    description: "TBox 클래스·속성 또는 온톨로지 구조 정의를 근거로 한 답변입니다.",
  },
};

const state = {
  rag: null,
  activeStage: null,
};

const elements = {
  conversation: document.querySelector("#conversation"),
  form: document.querySelector("#query-form"),
  input: document.querySelector("#query-input"),
  submit: document.querySelector("#submit-button"),
  clear: document.querySelector("#clear-conversation"),
  status: document.querySelector("#engine-status"),
  knowledgeCount: document.querySelector("#knowledge-count"),
  repositoryLink: document.querySelector("#repository-link"),
};

function createElement(tagName, className, text) {
  const element = document.createElement(tagName);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function provenanceForKind(kind) {
  if (kind === "abox_asserted_fact" || kind === "abox_individual") {
    return PROVENANCE.asserted;
  }
  if (
    kind === "inferred_fact" ||
    kind === "reasoner" ||
    kind === "reasoner_constraint" ||
    kind === "swrl_rule"
  ) {
    return PROVENANCE.inferred;
  }
  return PROVENANCE.modeled;
}

function stageLabel(stage) {
  return Number(stage) === 0 ? "공통 지식" : `${stage}단계`;
}

function githubRepositoryUrl() {
  if (!window.location.hostname.endsWith(".github.io")) return null;
  const owner = window.location.hostname.split(".")[0];
  const segments = window.location.pathname.split("/").filter(Boolean);
  if (segments.length === 0) return `https://github.com/${owner}/${owner}.github.io`;
  return `https://github.com/${owner}/${segments[0]}`;
}

function githubSourceUrl(source) {
  const repository = githubRepositoryUrl();
  if (!repository) return null;

  const match = String(source).match(/^(.+?)(?::(\d+)(?:-(\d+))?)?$/);
  if (!match) return repository;
  const [, path, startLine, endLine] = match;
  const anchor = startLine ? `#L${startLine}${endLine ? `-L${endLine}` : ""}` : "";
  return `${repository}/blob/main/${path}${anchor}`;
}

function setEngineStatus(message, status) {
  elements.status.lastChild.textContent = ` ${message}`;
  elements.status.classList.toggle("is-ready", status === "ready");
  elements.status.classList.toggle("is-error", status === "error");
}

function appendUserMessage(question) {
  const article = createElement("article", "message user-message");
  article.append(createElement("p", "", question));
  elements.conversation.append(article);
}

function createBadge(text, className = "") {
  return createElement("span", `badge ${className}`.trim(), text);
}

function createEvidenceCard(result, rank) {
  const { chunk, score } = result;
  const article = createElement("li", "evidence-card");
  const metadata = createElement("div", "evidence-meta");
  metadata.append(
    createElement("span", "evidence-rank", String(rank).padStart(2, "0")),
    createBadge(stageLabel(chunk.stage)),
    createBadge(KIND_LABELS[chunk.kind] ?? chunk.kind),
    createBadge(`관련도 ${score.toFixed(1)}`),
  );

  article.append(metadata);
  article.append(createElement("h4", "", chunk.title));
  article.append(createElement("p", "", chunk.content));

  const source = createElement("div", "evidence-source");
  source.append(createElement("code", "", chunk.source));
  const sourceUrl = githubSourceUrl(chunk.source);
  if (sourceUrl) {
    const link = createElement("a", "source-link", "GitHub에서 코드 보기 ↗");
    link.href = sourceUrl;
    link.target = "_blank";
    link.rel = "noreferrer";
    source.append(link);
  }
  article.append(source);
  return article;
}

function appendAssistantAnswer(response) {
  const article = createElement("article", "message assistant-message");
  const provenance = provenanceForKind(response.primary.kind);

  const answerCard = createElement("div", "answer-card");
  const badges = createElement("div", "answer-badges");
  badges.append(
    createBadge(stageLabel(response.primary.stage)),
    createBadge(
      provenance.label,
      provenance.className,
    ),
    createBadge(KIND_LABELS[response.primary.kind] ?? response.primary.kind),
  );
  answerCard.append(badges);
  answerCard.append(createElement("h3", "answer-title", "검색된 핵심 답변"));
  answerCard.append(createElement("p", "answer-text", response.answer));

  const provenanceNote = createElement("div", "provenance-note");
  provenanceNote.append(
    createElement("strong", "", "근거 유형"),
    createElement("span", "", provenance.description),
  );
  answerCard.append(provenanceNote);
  article.append(answerCard);

  const details = createElement("details", "evidence-details");
  details.open = true;
  details.append(createElement("summary", "", `검색 근거 ${response.results.length}개 보기`));
  const list = createElement("ol", "evidence-list");
  response.results.forEach((result, index) => list.append(createEvidenceCard(result, index + 1)));
  details.append(list);
  article.append(details);

  elements.conversation.append(article);
}

function appendEmptyAnswer() {
  const article = createElement("article", "message assistant-message");
  article.append(
    createElement(
      "div",
      "empty-answer",
      "관련 근거를 찾지 못했습니다. 클래스명, 속성명, 개체명 또는 1~5단계 번호를 포함해 다시 질문해 주세요.",
    ),
  );
  elements.conversation.append(article);
}

function scrollConversationToBottom() {
  elements.conversation.scrollTo({
    top: elements.conversation.scrollHeight,
    behavior: "smooth",
  });
}

function askQuestion(question) {
  const cleanQuestion = question.trim();
  if (!cleanQuestion || !state.rag) return;

  appendUserMessage(cleanQuestion);
  const response = state.rag.answer(cleanQuestion, {
    topK: 4,
    stageFilter: state.activeStage,
  });

  if (response) appendAssistantAnswer(response);
  else appendEmptyAnswer();

  elements.input.value = "";
  elements.submit.disabled = true;
  scrollConversationToBottom();

  const url = new URL(window.location.href);
  url.searchParams.set("q", cleanQuestion);
  window.history.replaceState({}, "", url);
}

function setActiveStage(stage) {
  state.activeStage = stage === "all" ? null : Number(stage);

  document.querySelectorAll("[data-stage]").forEach((button) => {
    const isActive = button.dataset.stage === String(stage);
    button.classList.toggle("is-active", isActive);
    button.setAttribute("aria-pressed", String(isActive));
  });

  const scope = state.activeStage === null ? "전체 지식" : `${state.activeStage}단계`;
  elements.input.placeholder = `${scope}에 질문하세요`;
  elements.input.focus({ preventScroll: true });
}

function clearConversation() {
  elements.conversation.querySelectorAll(".message:not(.welcome-message)").forEach((message) => message.remove());
  const url = new URL(window.location.href);
  url.searchParams.delete("q");
  window.history.replaceState({}, "", url);
  elements.input.focus();
}

function bindEvents() {
  elements.form.addEventListener("submit", (event) => {
    event.preventDefault();
    askQuestion(elements.input.value);
  });

  elements.input.addEventListener("input", () => {
    elements.submit.disabled = !state.rag || elements.input.value.trim().length === 0;
  });

  elements.input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      elements.form.requestSubmit();
    }
  });

  elements.clear.addEventListener("click", clearConversation);

  document.querySelectorAll("[data-question]").forEach((button) => {
    button.addEventListener("click", () => askQuestion(button.dataset.question));
  });

  document.querySelectorAll("[data-stage]").forEach((button) => {
    button.addEventListener("click", () => setActiveStage(button.dataset.stage));
  });

  document.querySelectorAll("[data-stage-shortcut]").forEach((button) => {
    button.addEventListener("click", () => {
      setActiveStage(button.dataset.stageShortcut);
      document.querySelector("#rag-search").scrollIntoView({ behavior: "smooth" });
    });
  });
}

async function initialize() {
  bindEvents();

  const repository = githubRepositoryUrl();
  if (repository) {
    elements.repositoryLink.href = repository;
    elements.repositoryLink.hidden = false;
  }

  try {
    const response = await fetch(DATA_URL, { cache: "no-store" });
    if (!response.ok) throw new Error(`지식 베이스 응답 오류: ${response.status}`);
    const payload = await response.json();
    state.rag = new LocalOntologyRAG(payload.documents);
    elements.knowledgeCount.textContent = String(payload.documents.length).padStart(2, "0");
    elements.submit.disabled = elements.input.value.trim().length === 0;
    setEngineStatus(`${payload.documents.length}개 지식 단위 준비됨`, "ready");

    const initialQuestion = new URL(window.location.href).searchParams.get("q");
    if (initialQuestion) askQuestion(initialQuestion);
  } catch (error) {
    console.error(error);
    setEngineStatus("지식 베이스를 불러오지 못함", "error");
    elements.conversation.append(
      createElement(
        "div",
        "empty-answer",
        "웹 서버를 통해 페이지를 열었는지 확인해 주세요. GitHub Pages에서는 자동으로 정상 로드됩니다.",
      ),
    );
  }
}

initialize();
