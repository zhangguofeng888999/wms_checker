# hybrid_search.py —— 向量语义 + BM25 关键词 RRF 混合检索引擎（内含 1 处暗坑，请找出并修复）
from rag_search import search_sop
from bm25_search import bm25_search


def rrf_fuse(vector_hits, bm25_hits, k=60, top_k=3):
    """
    RRF（倒数排名融合算法）：
    不比较两路检索的原始分，只按排名累加 1 / (k + rank)，实现双路公平融合。
    """
    rrf_scores = {}
    doc_map = {}

    # 第 1 路：向量语义检索排名计分
    for rank, (score, item) in enumerate(vector_hits, start=1):
        doc_id = item["id"]
        doc_map[doc_id] = item
        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0.0) + 1.0 / (k + rank)

    # 第 2 路：BM25 关键词检索排名计分（忽略 0 分无关条目）
    for rank, (score, item) in enumerate(bm25_hits, start=1):
        if score <= 0:
            continue
        doc_id = item["id"]
        doc_map[doc_id] = item
        rrf_scores[doc_id] = rrf_scores.get(doc_id, 0.0) + 1.0 / (k + rank)

    ranked = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)
    return [(rrf_score, doc_map[doc_id]) for doc_id, rrf_score in ranked[:top_k]]


def hybrid_search(query, top_k=3):
    """同时运行向量检索 + BM25 检索，返回 (RRF融合结果, 向量最高分, embed_tokens)"""
    vec_hits, embed_tokens = search_sop(query, top_k=5)
    bm25_hits = bm25_search(query, top_k=5)
    best_vec_score = vec_hits[0][0] if vec_hits else 0.0
    fused_hits = rrf_fuse(vec_hits, bm25_hits, top_k=top_k)
    return fused_hits, best_vec_score, embed_tokens

if __name__ == "__main__":
    for q in ["东西摔坏赔800块找谁批？", "第5条 重点抽检"]:
        print(f"\n=== 混合检索 (Vector + BM25 + RRF)：{q} ===")
        hits, best_vec_score, tokens = hybrid_search(q, top_k=2)
        for score, item in hits:
            print(f"  [RRF={score:.4f} | 第{item.get('page', '?')}页] {item['text']}")
        print(f"  （向量编码仅耗 {tokens} tokens）")