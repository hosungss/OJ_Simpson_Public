# O.J. Simpson 온톨로지 로컬 RAG

`work/oj_tbox_classes.py`에 구현된 1~5단계를 질문할 수 있는 작은 온톨로지 RAG입니다.

## 지식 구성

- 1단계: 온톨로지 IRI와 네임스페이스
- 2단계: TBox 클래스, 객체 속성, 데이터 속성
- 3단계: ABox 개체와 직접 입력한 사실
- 4단계: SWRL R1·R4 규칙
- 5단계: HermiT·Pellet 추론과 검증 결과
- 공통 메타데이터: 단계, 지식 유형, 원본 코드 위치, 명시/추론 여부

검색은 한국어·영문 별칭과 문자 n-gram을 결합한 BM25 방식입니다. 검색된 지식의 근거 답변을 조합하므로 별도 패키지, 벡터 데이터베이스, API 키 없이 바로 실행됩니다.

현재 버전은 검색 근거에 이미 작성된 설명을 조합하는 로컬·추출형 RAG입니다. 따라서 외부 LLM 없이 재현 가능하고 답변 근거가 분명합니다. 이후 OpenAI API나 로컬 LLM을 연결하면 동일한 검색 결과를 컨텍스트로 사용해 더 자유로운 생성형 답변 모드로 확장할 수 있습니다.

## 실행

VS Code 터미널에서 프로젝트 루트로 이동한 뒤 실행합니다.

```bash
/usr/local/bin/python3.14 rag/rag_oj_trial.py
```

한 번만 질문하고 종료할 수도 있습니다.

```bash
/usr/local/bin/python3.14 rag/rag_oj_trial.py \
  --question "Nicole_Brown의 배우자는 누구이며 왜 자동으로 연결되었어?"
```

대화형 모드 종료 명령은 `:q` 또는 `:quit`입니다.

## 테스트

```bash
/usr/local/bin/python3.14 rag/test_rag_oj_trial.py
```

대표 질문이 올바른 1순위 지식 단위를 검색하는지와 답변에 코드 출처가 포함되는지를 검사합니다.

## 질문 예시

- `2단계 클래스 계층을 설명해줘`
- `Nicole_Brown의 배우자는 누구야?`
- `Criminal_Trial과 Rodney_King이 왜 연결돼?`
- `R1의 전제와 결론은 무엇이야?`
- `R4에서 SIGNIFICANT가 생성되는 과정을 설명해줘`
- `HermiT 외에 Pellet을 왜 사용했어?`
- `명시 사실과 추론 사실의 차이는 뭐야?`

## NS-PdM 확장 방향

현재 `knowledge_base.json`의 지식 단위를 다음과 같이 치환하면 같은 구조를 NS-PdM에 재사용할 수 있습니다.

| 현재 연습 | NS-PdM 확장 예시 |
|---|---|
| Person, Evidence, LegalCase | Asset, Sensor, FailureMode, WorkOrder |
| 현장 혈흔·증거 오염 | 센서 관측값·데이터 품질 |
| SWRL R1·R4 | 이상 진단·정비 우선순위 규칙 |
| 명시 ABox 사실 | 실시간 센서값·정비 이력 |
| 추론 결과 | 고장 징후·원인·권고 조치 |

NS-PdM에서는 특히 답변마다 `관측 사실`, `규칙`, `추론 결과`를 구분해 provenance를 유지하는 것이 중요합니다.
