import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { LocalOntologyRAG } from "../web/rag-engine.mjs";

const knowledgePath = new URL("../rag/knowledge_base.json", import.meta.url);
const payload = JSON.parse(await readFile(knowledgePath, "utf8"));
const rag = new LocalOntologyRAG(payload.documents);

const cases = new Map([
  ["Nicole_Brown의 배우자는 누구이며 왜 자동 연결돼?", "stage2_married_to"],
  ["Criminal_Trial과 Rodney_King은 왜 연결돼?", "stage2_preceded_by"],
  ["R1의 전제와 결론은 무엇이야?", "stage4_rule_r1"],
  ["R4에서 SIGNIFICANT가 생성되는 과정은?", "stage4_rule_r4"],
  ["HermiT 외에 Pellet을 왜 사용했어?", "stage5_pellet_data_values"],
  ["2단계 클래스 계층을 설명해줘", "stage2_class_hierarchy"],
  ["명시 사실과 추론 사실의 차이는?", "asserted_vs_inferred"],
]);

for (const [question, expectedId] of cases.entries()) {
  const [result] = rag.retrieve(question, { topK: 1 });
  assert.ok(result, `검색 결과가 없습니다: ${question}`);
  assert.equal(
    result.chunk.id,
    expectedId,
    `잘못된 1순위 결과: ${question}`,
  );
}

const filtered = rag.retrieve("R4 규칙은 무엇이야?", {
  topK: 3,
  stageFilter: 4,
});
assert.ok(filtered.length > 0);
assert.ok(filtered.every(({ chunk }) => chunk.stage === 0 || chunk.stage === 4));

console.log(`Web RAG tests passed: ${cases.size} representative questions`);
