# GitHub 업로드 및 Pages 공개 가이드

이 문서는 `oj-ontology-rag-github.zip`을 GitHub에 올리고 교수님께 웹 주소를 전달하는 절차를 설명합니다.

## 1. 압축 해제

ZIP 파일을 먼저 압축 해제합니다. ZIP 파일 자체를 GitHub 저장소에 올리면 웹사이트가 실행되지 않습니다.

압축을 풀면 다음과 같은 최상위 파일과 폴더가 보여야 합니다.

```text
oj-ontology-rag-github/
├── .github/workflows/pages.yml
├── docs/
├── rag/
├── scripts/
├── web/
├── work/
├── .gitignore
├── README.md
├── UPLOAD_GUIDE_KO.md
└── PACKAGE_MANIFEST.md
```

## 2. GitHub 저장소 생성

1. GitHub에 로그인합니다.
2. **New repository**를 선택합니다.
3. 저장소 이름은 `oj-ontology-rag`를 권장합니다.
4. GitHub Free에서 Pages를 사용하려면 **Public** 저장소를 선택합니다.
5. `Add a README file`, `.gitignore`, `License`는 선택하지 않고 빈 저장소를 생성합니다.

## 3. 파일 업로드

### 방법 A: Git 명령 사용

압축을 푼 폴더의 터미널에서 다음 명령을 실행합니다.

```bash
git init -b main
git add .
git commit -m "Publish OJ ontology RAG"
git remote add origin https://github.com/GITHUB_ID/oj-ontology-rag.git
git push -u origin main
```

`GITHUB_ID`는 본인의 GitHub 사용자명으로 바꿉니다.

### 방법 B: GitHub 웹 화면 사용

1. 빈 저장소에서 **Add file → Upload files**를 선택합니다.
2. 압축을 푼 `oj-ontology-rag-github` 폴더 내부의 파일과 폴더를 업로드합니다.
3. `Commit changes`를 선택합니다.
4. `.github/workflows/pages.yml`이 저장소에 포함됐는지 반드시 확인합니다.

macOS Finder에서 `.github` 폴더가 보이지 않으면 `Command + Shift + .`를 눌러 숨김 파일을 표시할 수 있습니다. 웹 업로드보다 Git 명령 또는 GitHub Desktop 사용을 권장합니다.

## 4. GitHub Pages 활성화

1. 저장소에서 **Settings → Pages**로 이동합니다.
2. **Build and deployment → Source**를 **GitHub Actions**로 선택합니다.
3. **Actions** 탭에서 `Deploy ontology RAG to GitHub Pages` 작업을 확인합니다.
4. 첫 자동 실행이 Pages 설정 전에 실패했다면 **Run workflow**를 눌러 다시 실행합니다.
5. 작업이 완료되면 **Settings → Pages → Visit site**를 선택합니다.

공개 주소는 다음 형식입니다.

```text
https://GITHUB_ID.github.io/oj-ontology-rag/
```

## 5. 교수님께 전달할 내용

```text
O.J. Simpson 사건 기반 온톨로지 구축 및 RAG 검색 페이지입니다.
아래 주소에서 TBox, ABox, SWRL 규칙과 추론 결과를 직접 질문할 수 있습니다.

웹 주소: https://GITHUB_ID.github.io/oj-ontology-rag/
소스 코드: https://github.com/GITHUB_ID/oj-ontology-rag
```

추천 질문은 다음과 같습니다.

- `Nicole_Brown의 배우자는 누구이며 왜 자동 연결되었어?`
- `Criminal_Trial과 Rodney_King은 왜 연결돼?`
- `R1의 전제와 결론은 무엇이야?`
- `R4에서 SIGNIFICANT가 생성되는 과정을 설명해줘`
- `HermiT 외에 Pellet을 왜 사용했어?`
- `명시 사실과 추론 사실은 어떻게 달라?`

## 6. 문제 해결

### 웹사이트에 404가 표시되는 경우

- 저장소 기본 브랜치가 `main`인지 확인합니다.
- **Settings → Pages → Source**가 `GitHub Actions`인지 확인합니다.
- **Actions** 탭에서 실패한 단계와 재실행 버튼을 확인합니다.

### 지식 베이스 로딩 오류가 표시되는 경우

- `rag/knowledge_base.json`이 저장소에 있는지 확인합니다.
- Actions의 `Build static RAG site` 단계가 성공했는지 확인합니다.
- `web/index.html`을 `file://` 주소로 직접 열면 브라우저 보안 정책으로 JSON 검색이 제한될 수 있습니다. GitHub Pages 주소나 로컬 HTTP 서버에서 확인합니다.

### 공개 범위 주의

Public 저장소와 GitHub Pages 주소는 인터넷에 공개됩니다. 현재 패키지에는 API 키, `.env`, 원본 PDF, 렌더링 임시 파일을 포함하지 않았습니다.

## 공식 참고 문서

- [GitHub Pages 사이트 생성](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site)
- [GitHub Pages Actions 배포](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)

