# bm25_search.py —— 零依赖纯手写中文 BM25 关键词检索引擎（0 Token，内含 1 处暗坑，请找出并修复）
import json
import math
import re
from collections import Counter


def tokenize(text):
    """把文本拆成搜索词零件：英文数字保持整体 + 中文单字与双字词（2-gram）"""
    text = text.lower()
    # 1. 提取英文/数字整词（如 sku、500、24）和单个汉字
    tokens = re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]", text)
    # 2. 补充相邻双字组合，提升“双签”“抽检”“账期”等中文词精准度
    bigrams = [tokens[i] + tokens[i + 1] for i in range(len(tokens) - 1)]
    return tokens + bigrams


def bm25_search(query, index_path="sop_index.json", top_k=3, k1=1.5, b=0.75):
    """纯本地 BM25 关键词检索，返回 [(score, item), ...]"""
    with open(index_path, "r", encoding="utf-8") as f:
        docs = json.load(f)

    if not docs:
        return []

    tokenized_docs = [tokenize(d["text"]) for d in docs]
    doc_lens = [len(t) for t in tokenized_docs]
    avg_dl = sum(doc_lens) / len(docs)
    N = len(docs)

    # 统计每个词出现在多少个文档块里（df：文档频率）
    df = Counter()
    for tokens in tokenized_docs:
        for word in set(tokens):
            df[word] += 1

    query_tokens = tokenize(query)
    scored = []
    for doc, tokens, dl in zip(docs, tokenized_docs, doc_lens):
        tf_map = Counter(tokens)
        score = 0.0
        for word in query_tokens:
            if word not in tf_map:
                continue
            tf = tf_map[word]
            # IDF：物以稀为贵系数（越稀有的词权重越高）
            idf = math.log((N - df[word] + 0.5) / (df[word] + 0.5) + 1.0)
            # TF 饱和打分：命中越多分越高，但避免同一词刷屏垄断
            score += idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * dl / avg_dl))
        scored.append((score, doc))

    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:top_k]


if __name__ == "__main__":
    for q in ["第5条 重点抽检", "账期缩短 7天"]:
        print(f"\n=== BM25 关键词检索：{q} ===")
        hits = bm25_search(q, top_k=2)
        for score, item in hits:
            print(f"  [BM25={score:.4f} | 第{item.get('page', '?')}页] {item['text']}")