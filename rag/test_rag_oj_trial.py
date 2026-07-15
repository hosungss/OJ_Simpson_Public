"""로컬 온톨로지 RAG의 핵심 검색 동작 회귀 테스트."""

import unittest

from rag_oj_trial import LocalOntologyRAG, load_knowledge_base


class LocalOntologyRAGTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rag = LocalOntologyRAG(load_knowledge_base())

    def test_representative_questions_retrieve_expected_primary_chunk(self) -> None:
        cases = {
            "Nicole_Brown의 배우자는 누구이며 왜 자동 연결돼?": "stage2_married_to",
            "Criminal_Trial과 Rodney_King은 왜 연결돼?": "stage2_preceded_by",
            "R1의 전제와 결론은 무엇이야?": "stage4_rule_r1",
            "R4에서 SIGNIFICANT가 생성되는 과정은?": "stage4_rule_r4",
            "HermiT 외에 Pellet을 왜 사용했어?": "stage5_pellet_data_values",
            "2단계 클래스 계층을 설명해줘": "stage2_class_hierarchy",
            "명시 사실과 추론 사실의 차이는?": "asserted_vs_inferred",
        }

        for question, expected_chunk_id in cases.items():
            with self.subTest(question=question):
                result = self.rag.retrieve(question, top_k=1)
                self.assertTrue(result)
                self.assertEqual(result[0].chunk.chunk_id, expected_chunk_id)

    def test_answer_contains_provenance(self) -> None:
        answer = self.rag.answer("R1 규칙을 설명해줘", top_k=2)

        self.assertIn("검색 근거:", answer)
        self.assertIn("work/oj_tbox_classes.py", answer)
        self.assertIn("4단계", answer)


if __name__ == "__main__":
    unittest.main()
