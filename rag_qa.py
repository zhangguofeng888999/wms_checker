# rag_qa.py —— 带 PDF 页码精准溯源的制度问答模块 v2（内含 1 处静默暗坑，请找出并修复）
import requests
from env_utils import load_env, get_proxies
from rag_search import search_sop


def ask_sop(question, top_k=2, min_score=0.30):
    """检索制度库 -> 阈值拦截 -> 带文件名与页码出处生成回答"""
    hits, embed_tokens = search_sop(question, top_k=top_k)
    best_score = hits[0][0] if hits else 0.0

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
    for score, item in hits:
        if score >= min_score:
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
    res = ask_sop("东西摔坏赔800块找谁批？")
    print("回答：", res["answer"])
    print("出处：", res["sources"])
    print(f"消耗：embed={res['embed_tokens']} tokens, chat={res['chat_tokens']} tokens")