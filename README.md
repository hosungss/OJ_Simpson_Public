# O.J. Simpson Trial Ontology RAG

O.J. Simpson 사건 보고서를 기반으로 온톨로지 구축 1~5단계를 연습하고, 해당 지식을 브라우저에서 질문할 수 있도록 만든 교육용 RAG 프로젝트입니다.

## 구성

- `work/oj_tbox_classes.py`: TBox, ABox, SWRL 규칙, HermiT·Pellet 추론
- `rag/knowledge_base.json`: 웹과 CLI가 함께 사용하는 정제된 지식 베이스
- `rag/rag_oj_trial.py`: 의존성 없는 로컬 CLI RAG
- `web/`: GitHub Pages용 정적 웹 RAG
- `.github/workflows/pages.yml`: GitHub Pages 자동 배포
- `docs/PROJECT_OVERVIEW_KO.md`: 1~5단계 및 RAG 상세 설명서
- `UPLOAD_GUIDE_KO.md`: GitHub 업로드와 Pages 공개 안내

## 웹 RAG 로컬 실행

```bash
python3 scripts/build_pages.py
python3 -m http.server 8000 --directory _site
```

브라우저에서 `http://localhost:8000`을 열면 됩니다.

## 테스트

```bash
python3 rag/test_rag_oj_trial.py
python3 scripts/test_pages_build.py
node scripts/test_web_rag.mjs
```

두 테스트는 배우자 대칭성, 사건 추이성, R1, R4, HermiT/Pellet 역할, 클래스 계층, 명시/추론 지식 구분을 검사합니다.

## GitHub 업로드 ZIP 생성

```bash
python3 scripts/package_github.py
```

`dist/oj-ontology-rag-github.zip`이 생성됩니다. 압축을 푼 뒤 내부 파일을 GitHub 저장소에 업로드합니다. 자세한 절차는 `UPLOAD_GUIDE_KO.md`에서 확인할 수 있습니다.

## GitHub Pages 공개

1. 이 프로젝트를 GitHub의 `main` 브랜치에 업로드합니다.
2. 저장소의 **Settings → Pages**로 이동합니다.
3. **Build and deployment → Source**를 **GitHub Actions**로 선택합니다.
4. Actions의 `Deploy ontology RAG to GitHub Pages` 작업이 끝나면 Pages 화면의 **Visit site**를 선택합니다.

공개 주소는 일반적으로 다음 형식입니다.

```text
https://<GitHub 사용자명>.github.io/<저장소명>/
```

웹 검색은 모든 계산을 방문자의 브라우저 안에서 수행합니다. API 키나 별도 서버는 필요하지 않습니다.
