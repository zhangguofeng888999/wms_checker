# rag_index.py —— RAG 第二齿轮：调用 Embedding 接口将文本块转为向量并存为本地索引
import json
import requests
from env_utils import load_env, get_proxies
from rag_chunker import chunk_text


def get_embeddings(texts, config):
    """一次性将多段文本发给 OpenAI Embeddings 接口，返回对应的向量列表"""
    # 下面这行接口路径故意留了 1 处暗坑（聊天走 /chat/completions，算向量应该走什么路径？）
    url = f"{config['OPENAI_BASE_URL']}/embeddings"
    headers = {
        "Authorization": f"Bearer {config['OPENAI_API_KEY']}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "text-embedding-3-small",
        "input": texts,
    }

    resp = requests.post(
        url, headers=headers, json=payload, proxies=get_proxies(config), timeout=30
    )
    data = resp.json()
    if resp.status_code != 200:
        raise RuntimeError(f"Embedding 接口调用失败（状态码 {resp.status_code}）：{data}")

    # OpenAI 返回的 data["data"] 是列表，按顺序取出每段文本对应的 embedding 向量
    embeddings = [item["embedding"] for item in data["data"]]
    total_tokens = data["usage"]["total_tokens"]
    return embeddings, total_tokens


def build_index(sop_path="wms_sop.txt", index_path="sop_index.json"):
    with open(sop_path, mode="r", encoding="utf-8") as f:
        sop_text = f.read()

    chunks = chunk_text(sop_text, chunk_size=120, overlap=30)
    config = load_env()

    embeddings, total_tokens = get_embeddings(chunks, config)

    # 把“编号 + 原文 + 1536维向量”打包成结构化账本存盘
    records = []
    for idx, (chunk, vector) in enumerate(zip(chunks, embeddings), start=1):
        records.append({
            "id": idx,
            "text": chunk,
            "embedding": vector,
        })

    with open(index_path, mode="w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    dim = len(embeddings[0])
    print(f"知识库索引构建完成：{index_path}")
    print(f"共索引 {len(records)} 个文本块，每个向量维度：{dim}，本次消耗 {total_tokens} tokens")


if __name__ == "__main__":
    build_index()