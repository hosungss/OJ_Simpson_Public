# O.J. Simpson 사건 기반 온톨로지 및 RAG 프로젝트 설명서

## 1. 프로젝트 목적

이 프로젝트는 사건 보고서의 인물, 증거, 법적 사건과 관계를 OWL 온톨로지로 모델링하고, SWRL 규칙과 논리 추론기를 이용해 새로운 지식을 도출하는 실습입니다. 구축된 지식은 브라우저 기반 RAG에서 질문할 수 있도록 정리했습니다.

NS-PdM 온톨로지에서는 인물·증거·사건을 설비·센서·고장·정비 작업으로 치환할 수 있으므로, 본 프로젝트는 클래스 설계부터 추론 근거 제시까지의 축소 연습으로 볼 수 있습니다.

## 2. 온톨로지 구축 1~5단계

| 단계 | 구현 내용 | 핵심 산출물 |
|---|---|---|
| 1단계 | 온톨로지 생성 | `onto_iri = "http://OJS.trial"` |
| 2단계 | TBox 모델링 | 클래스 계층, 객체 속성, 데이터 속성 |
| 3단계 | ABox 주입 | 실제 개체와 직접 입력한 사건 사실 |
| 4단계 | SWRL 규칙 | R1 용의자 규칙, R4 합리적 의심 규칙 |
| 5단계 | 추론 및 검증 | 대칭성, 추이성, R1, R4 결과 |

### 2.1 클래스 계층

`Person`을 상위 클래스로 두고 다음 클래스를 하위에 배치합니다.

- `Defendant`: 피고인
- `Victim`: 피해자
- `Detective`: 형사

`Evidence`와 `LegalCase`는 `Person`과 독립된 클래스입니다.

### 2.2 객체 속성

- `marriedTo`: `Person → Person`, 대칭 속성
- `precededBy`: `LegalCase → LegalCase`, 추이 속성
- `foundBy`: `Evidence → Detective`
- `isSuspectIn`: `Person → LegalCase`

### 2.3 데이터 속성

- `hasBloodAtScene`: 현장 혈흔 여부, `bool`
- `hasContamination`: 증거 오염 수준, `str`
- `hasPerjury`: 형사 위증 여부, `bool`
- `hasReasonableDoubt`: 합리적 의심 수준, `str`

## 3. 명시 지식과 추론 지식

### 명시 지식

ABox에 직접 입력한 사실입니다.

- `OJ_Simpson.hasBloodAtScene = True`
- `OJ_Simpson.marriedTo = Nicole_Brown`
- `Criminal_Trial.precededBy = LA_Riots`
- `LA_Riots.precededBy = Rodney_King`
- `Bloody_Gloves.hasContamination = "HIGH"`
- `Bloody_Gloves.foundBy = Mark_Fuhrman`
- `Mark_Fuhrman.hasPerjury = True`

### 추론 지식

TBox 속성 특성이나 SWRL 규칙을 reasoner가 적용하여 도출한 사실입니다.

- 대칭성: `Nicole_Brown.marriedTo = OJ_Simpson`
- 추이성: `Criminal_Trial.precededBy = Rodney_King`
- R1: `OJ_Simpson.isSuspectIn = Murder_1994`
- R4: `Criminal_Trial.hasReasonableDoubt = "SIGNIFICANT"`

## 4. SWRL 규칙

### R1 용의자 규칙

```text
Defendant(?p), hasBloodAtScene(?p, true)
→ isSuspectIn(?p, Murder_1994)
```

피고인이면서 현장 혈흔이 확인된 사람은 `Murder_1994` 사건의 용의자로 도출됩니다.

### R4 합리적 의심 규칙

```text
Evidence(?e), hasContamination(?e, "HIGH"),
foundBy(?e, ?d), Detective(?d), hasPerjury(?d, true)
→ hasReasonableDoubt(Criminal_Trial, "SIGNIFICANT")
```

오염도가 높은 증거를 발견한 형사에게 위증 사실이 있으면 `Criminal_Trial`에 중대한 합리적 의심이 있다고 도출합니다.

## 5. 추론기 역할

HermiT는 객체 속성의 대칭성·추이성과 R1 객체 관계를 검증합니다. Owlready2의 HermiT 파이썬 인터페이스는 추론된 문자열 데이터 속성값을 구체화하지 못하므로, R4의 `SIGNIFICANT` 값은 Pellet의 데이터 속성 추론 기능으로 확인합니다.

## 6. RAG 구성

브라우저 RAG는 다음 순서로 동작합니다.

1. 사용자가 자연어 질문을 입력합니다.
2. 질문을 한국어·영문 용어와 문자 n-gram으로 토큰화합니다.
3. BM25 방식으로 관련 지식 단위를 검색합니다.
4. 가장 높은 관련도의 답변을 제시합니다.
5. 단계, 지식 유형, 원본 코드 위치와 검색 근거를 함께 표시합니다.

현재 웹 RAG는 정적 지식 베이스를 방문자의 브라우저에서 검색하므로 별도 서버와 API 키가 필요하지 않습니다.

## 7. NS-PdM 확장 관점

| 현재 프로젝트 | NS-PdM 확장 예시 |
|---|---|
| `Person` | 설비, 부품, 작업자 |
| `Evidence` | 센서 관측값, 검사 결과 |
| `LegalCase` | 고장 이벤트, 정비 작업 |
| `hasContamination` | 센서 품질, 결측·노이즈 상태 |
| SWRL 용의자 규칙 | 고장 원인 후보 규칙 |
| 합리적 의심 | 진단 신뢰도 또는 데이터 신뢰성 경고 |

NS-PdM에서도 관측값, 모델 정의, 진단 규칙, 추론 결과를 분리하여 provenance를 유지하는 것이 핵심입니다.

## 8. 주요 파일

- `work/oj_tbox_classes.py`: TBox, ABox, SWRL, reasoner
- `rag/knowledge_base.json`: RAG 지식 베이스
- `rag/rag_oj_trial.py`: 로컬 CLI RAG
- `web/`: GitHub Pages 브라우저 RAG
- `.github/workflows/pages.yml`: 자동 배포
- `UPLOAD_GUIDE_KO.md`: GitHub 공개 절차

