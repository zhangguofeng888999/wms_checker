# test_hybrid_search.py —— BM25 与 RRF 混合检索离线单元测试（0 Token，内含 1 处暗坑，请找出并修复）
import json
import os
import tempfile
import unittest
from bm25_search import bm25_search
from hybrid_search import rrf_fuse


class TestHybridSearch(unittest.TestCase):
    def test_bm25_exact_match_ranks_first(self):
        """测试1：精确货号或条文号查询，BM25 必须把精确命中的条目排在第 1 名"""
        docs = [
            {"id": 1, "page": 1, "text": "第1条：普通入库核对流程说明"},
            {"id": 2, "page": 2, "text": "第5条：单月累计3次异常列入重点抽检名单"},
            {"id": 3, "page": 3, "text": "第6条：优质供应商享受账期缩短7天激励"},
        ]
        with tempfile.TemporaryDirectory() as tmp_dir:
            idx_path = os.path.join(tmp_dir, "mock_index.json")
            with open(idx_path, "w", encoding="utf-8") as f:
                json.dump(docs, f, ensure_ascii=False)

            hits = bm25_search("第5条 重点抽检", index_path=idx_path, top_k=2)
            self.assertEqual(hits[0][1]["id"], 2)
            self.assertGreater(hits[0][0], 0)

    def test_rrf_fuse_double_hit_wins(self):
        """测试2：在向量和BM25两边都排第2的“双料选手(id=2)”，综合分应击败只在单边排第1的选手"""
        doc1 = {"id": 1, "text": "只被向量排第1"}
        doc2 = {"id": 2, "text": "向量和BM25两边都排第2"}
        doc3 = {"id": 3, "text": "只被BM25排第1"}

        vec_hits = [(0.9, doc1), (0.8, doc2)]
        bm25_hits = [(15.0, doc3), (12.0, doc2)]

        fused = rrf_fuse(vec_hits, bm25_hits, k=60, top_k=3)
        self.assertEqual(fused[0][1]["id"], 2)


if __name__ == "__main__":
    unittest.main()