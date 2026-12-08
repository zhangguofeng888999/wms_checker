# rag_qa.py —— RAG 第四齿轮：返回结构化字典，同时兼容命令行与 FastAPI 调用
import argparse
import requests
from env_utils import load_env, get_proxies
from rag_search import search_sop


def ask_sop(question, top_k=2, min_score=0.30):
    """检索最相关的 SOP 片段，结合双保险防幻觉机制返回结构化结果字典"""
    hits, embed_tokens = search_sop(question, top_k=top_k)
    best_score = round(hits[0][0], 4)

    # 第一道防线：粗排相似度低于阈值，直接拦截拒答（0 聊天 Token）
    if best_score < min_score:
        return {
            "question": question,
            "answer": "当前 SOP 制度库未收录相关内容（已被相似度阈值拦截）。",
            "blocked": True,
            "best_score": best_score,
            "sources": [],
            "embed_tokens": embed_tokens,
            "chat_tokens": 0,
        }

    context_parts = []
    source_ids = []
    for score, rec in hits:
        source_ids.append(rec["id"])
        context_parts.append(f"[#{rec['id']}｜相似度 {score:.4f}]\n{rec['text']}")
    context_text = "\n\n".join(context_parts)

    config = load_env()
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
                    "你是严谨的企业仓储制度问答助手。请严格遵守以下规则：\n"
                    "1. 只能根据下方提供的【参考制度原文】回答问题，严禁编造任何未提及的金额、岗位或时效；\n"
                    "2. 回答末尾必须注明引用来源块编号（例如：引用来源：[#3]）；\n"
                    "3. 如果参考原文无法回答用户问题，必须明确回复：'当前 SOP 制度库未收录该问题的明确规定。'"
                ),
            },
            {
                "role": "user",
                "content": f"【参考制度原文】\n{context_text}\n\n【员工提问】\n{question}",
            },
        ],
    }

    resp = requests.post(
        url, headers=headers, json=payload, proxies=get_proxies(config), timeout=30
    )
    data = resp.json()
    if resp.status_code != 200:
        raise RuntimeError(f"大模型接口异常（状态码 {resp.status_code}）：{data}")

    return {
        "question": question,
        "answer": data["choices"][0]["message"]["content"],
        "blocked": False,
        "best_score": best_score,
        "sources": source_ids,
        "embed_tokens": embed_tokens,
        "chat_tokens": data["usage"]["total_tokens"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="仓储 SOP 制度 RAG 智能问答助手")
    parser.add_argument("question", help="要咨询的仓储制度问题")
    args = parser.parse_args()
    res = ask_sop(args.question)
    print(f"【提问】{res['question']}\n【回答】\n{res['answer']}\n（最高相似度 {res['best_score']}，来源 {res['sources']}）")