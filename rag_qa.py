# rag_qa.py —— 带 PDF 页码精准溯源的制度问答模块 v2（内含 1 处静默暗坑，请找出并修复）
import os

import requests
from hybrid_search import hybrid_search


def load_env():
    """加载环境变量，并兼容项目根目录下的 .env 文件。"""
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.isfile(env_path):
        with open(env_path, "r", encoding="utf-8") as env_file:
            for raw_line in env_file:
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                os.environ.setdefault(key, value)

    return {
        "OPENAI_API_KEY": os.environ["OPENAI_API_KEY"],
        "OPENAI_BASE_URL": os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
        "OPENAI_MODEL": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
    }


def get_proxies(config):
    """按代理环境变量构造 requests 的代理配置。"""
    proxies = {}
    for env_name in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        proxy = os.getenv(env_name)
        if proxy:
            proxies[env_name.lower().split("_", 1)[0]] = proxy
    if not proxies:
        return None
    return proxies


def ask_sop(question, top_k=3, min_score=0.30):
    """混合检索(向量+BM25+RRF) -> 向量门禁拦截 -> 带PDF页码生成回答"""
    hits, best_vec_score, embed_tokens = hybrid_search(question, top_k=top_k)
    best_score = best_vec_score  # 门禁用向量相似度，不用 RRF 分

    if not hits or best_score < min_score:
        return {
            "question": question,
            "answer": "当前制度库未收录相关规定，无法回答（已拦截，避免编造）。",
            "blocked": True,
            "best_score": round(best_score, 4),
            "sources": [],
            "embed_tokens": embed_tokens,
            "chat_tokens": 0,
        }

    context_lines = []
    sources = []
    for _, item in hits:
        src = item.get("source", "未知文件")
        page = item.get("page", "?")
        tag = f"{src} 第{page}页 (#{item['id']})"
        sources.append(tag)
        context_lines.append(f"[来源: {tag}]\n{item['text']}")

    context_text = "\n\n".join(context_lines)

    config = load_env()
    proxies = get_proxies(config)
    url = f"{config['OPENAI_BASE_URL']}/chat/completions"
    headers = {
        "Authorization": f"Bearer {config['OPENAI_API_KEY']}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": config["OPENAI_MODEL"],
        "temperature": 0.1,
        "messages": [
            {
                "role": "system",
                "content": (
                    "你是严谨的仓储制度问答助手。只能严格根据【参考制度条款】回答问题。"
                    "回答末尾必须用 [来源: 文件名 第X页 (#编号)] 标注出处。"
                    "如果条款里没有明确答案，直接回复“当前制度库未收录相关规定”，严禁编造。"
                ),
            },
            {
                "role": "user",
                "content": f"【参考制度条款】\n{context_text}\n\n【用户问题】\n{question}",
            },
        ],
    }

    resp = requests.post(url, headers=headers, json=payload, proxies=proxies, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    answer = data["choices"][0]["message"]["content"]
    chat_tokens = data["usage"]["total_tokens"]

    return {
        "question": question,
        "answer": answer,
        "blocked": False,
        "best_score": round(best_score, 4),
        "sources": sources,
        "embed_tokens": embed_tokens,
        "chat_tokens": chat_tokens,
    }


if __name__ == "__main__":
    
    for q in ["第5条重点抽检怎么规定的？", "公司食堂中午几点开饭？"]:
        res = ask_sop(q)
        print(f"\n问：{q}")
        print(f"答：{res['answer']} (blocked={res['blocked']}, best_score={res['best_score']})")