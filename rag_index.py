# rag_index.py —— 离线向量建库脚本 v2（升级支持 PDF 元数据，内含 1 处暗坑，请找出并修复）
import json
import requests
from env_utils import load_env, get_proxies
from pdf_parser import extract_pdf_chunks


def get_embeddings(texts, config, proxies):
    """批量调用 OpenAI /embeddings 接口，把多段文字转成 1536 维数字坐标"""
    url = f"{config['OPENAI_BASE_URL']}/embeddings"
    headers = {
        "Authorization": f"Bearer {config['OPENAI_API_KEY']}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "text-embedding-3-small",
        "input": texts,
    }
    resp = requests.post(url, headers=headers, json=payload, proxies=proxies, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    vectors = [item["embedding"] for item in data["data"]]
    total_tokens = data["usage"]["total_tokens"]
    return vectors, total_tokens


def build_index(pdf_path="wms_sop_v2.pdf", output_path="sop_index.json"):
    """解析 PDF -> 批量算向量 -> 连同页码元数据一起存进本地 JSON 向量库"""
    chunks = extract_pdf_chunks(pdf_path)
    texts = [c["text"] for c in chunks]

    config = load_env()
    proxies = get_proxies(config)
    vectors, total_tokens = get_embeddings(texts, config, proxies)

    index_data = []
    for chunk, vec in zip(chunks, vectors):
        index_data.append({
            "id": chunk["id"],

            "source": chunk["source"],  # 来源文件名
            "page": chunk["page"], 
            "text": chunk["text"],
            "embedding": vec,
        })

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(index_data, f, ensure_ascii=False, indent=2)

    sample = index_data[0]
    print(f"PDF 向量建库完成：{output_path}（共 {len(index_data)} 块，消耗 {total_tokens} tokens）")
    print(f"抽查第 1 块元数据：id={sample.get('id')}, source={sample.get('source')}, page={sample.get('page')}")


if __name__ == "__main__":
    build_index()