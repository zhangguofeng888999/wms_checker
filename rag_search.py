# rag_search.py —— RAG 第三齿轮：纯原生 Python 余弦相似度检索器
import json
import math
from env_utils import load_env
from rag_index import get_embeddings
from env_utils import load_env, get_proxies


def cosine_similarity(vec_a, vec_b):
    """用纯原生 Python 计算两个等长向量的余弦相似度（越接近 1.0 越相关）"""
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def search_sop(question, index_path="sop_index.json", top_k=2):
    """将用户提问向量化，与本地索引逐一比对，返回最相关的前 top_k 块制度"""
    with open(index_path, mode="r", encoding="utf-8") as f:
        records = json.load(f)

    config = load_env()
    # 只给用户这一句短短的提问算向量（消耗极少，不到 20 tokens）
    query_vectors, query_tokens = get_embeddings([question], config, get_proxies(config))
    query_vec = query_vectors[0]

    scored = []
    for rec in records:
        score = cosine_similarity(query_vec, rec["embedding"])
        scored.append((score, rec))

    
    scored.sort(key=lambda x: x[0], reverse=True)

    return scored[:top_k], query_tokens


if __name__ == "__main__":
    # 故意用和 SOP 原文几乎不重合的口语来测试“按意思搜索”
    test_question = "东西摔坏赔800块找谁批？"
    hits, tokens = search_sop(test_question, top_k=2)

    print(f"提问：{test_question}（提问向量化消耗 {tokens} tokens）\n")
    for rank, (score, rec) in enumerate(hits, start=1):
        print(f"【第 {rank} 名｜相似度 {score:.4f}｜块编号 #{rec['id']}】")
        print(rec["text"])
        print()