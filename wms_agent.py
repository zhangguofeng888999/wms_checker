# wms_agent.py —— 双工具多轮自主决策智能仓储 Agent（零框架原生实现）引用公司制度时，必须注明来源文件名和页码。
import json
import requests
from env_utils import load_env, get_proxies
from db_utils import query_errors_by_supplier
from rag_search import search_sop

# 注册两只手：左手查 SQLite 历史异常，右手查 SOP 向量知识库
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "query_supplier_errors",
            "description": "按供应商名称查询 SQLite 数据库中该供应商的历史入库异常记录",
            "parameters": {
                "type": "object",
                "properties": {
                    "supplier": {
                        "type": "string",
                        "description": "供应商完整名称，如：华东包装、晨光办公、得力文具",
                    }
                },
                "required": ["supplier"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_wms_sop",
            "description": "按语义检索《仓库入库异常与退货处理 SOP 制度手册》，查询处理规范、审批权限或整改时效",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "要检索的制度问题关键词或完整问句",
                    }
                },
                "required": ["query"],
            },
        },
    },
]


def dispatch_tool(func_name, args):
    """本地 Python 工具调度中心：带异常兜底，防止单个工具出错把整个 Agent 搞崩"""
    try:
        if func_name == "query_supplier_errors":
            rows = query_errors_by_supplier(args["supplier"])
            records = [
                {
                    "record_id": r[0],
                    "source": ("source", "未知文件"),
                    "page": ("page", "?"),
                    "sku": r[1],
                    "name": r[2],
                    "reason": r[3],
                    "created_at": r[4],
                }
                for r in rows
            ]
            result = {
                "supplier": args["supplier"],
                "total_error_count": len(records),
                "records": records,
            }
            return json.dumps(result, ensure_ascii=False)
        elif func_name == "search_wms_sop":
            hits, _ = search_sop(args["query"], top_k=3)
            # 只返回块编号、相似度和原文，不把 1536 维向量塞给大模型浪费 Token！
            clean_hits = [
                {"id": rec["id"], "score": round(score, 4), "text": rec["text"]}
                for score, rec in hits
            ]
            return json.dumps(clean_hits, ensure_ascii=False)
        else:
            return f"错误：未注册的工具名称 {func_name}"
    except Exception as e:
        return f"工具执行失败：{e}"


def call_chat_api(messages, config, tools=None):
    url = f"{config['OPENAI_BASE_URL']}/chat/completions"
    headers = {
        "Authorization": f"Bearer {config['OPENAI_API_KEY']}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": config["OPENAI_MODEL"],
        "temperature": 0.1,
        "messages": messages,
    }
    if tools:
        payload["tools"] = tools

    resp = requests.post(
        url, headers=headers, json=payload, proxies=get_proxies(config), timeout=30
    )
    data = resp.json()
    if resp.status_code != 200:
        raise RuntimeError(f"大模型调用失败（状态码 {resp.status_code}）：{data}")
    return data["choices"][0]["message"], data["usage"]["total_tokens"]


def run_wms_agent(question, max_steps=5):
    """带保险丝的多轮 Agent 循环：返回结构化字典，方便命令行和 FastAPI 共用"""
    config = load_env()
    messages = [
        {
            "role": "system",
            "content": (
                "你是智能仓储业务决策助手。你拥有查询历史错账数据库和检索仓库 SOP 制度两项工具。"
                "遇到涉及具体供应商错账或公司规章的问题，必须先调用对应工具查证真实数据再回答，严禁编造。"
            ),
        },
        {"role": "user", "content": question},
    ]

    tool_trace = []  # 记录大模型每一步调用了哪些工具（方便排查和前端展示思考过程）
    total_tokens = 0

    for step in range(1, max_steps + 1):
        assistant_msg, tokens = call_chat_api(messages, config, tools=TOOLS)
        total_tokens += tokens
        messages.append(assistant_msg)

        tool_calls = assistant_msg.get("tool_calls")
        if not tool_calls:
            # 大模型没再开申请单，说明信息已齐备，直接返回最终答案
            return {
                "question": question,
                "answer": assistant_msg["content"],
                "steps": step,
                "tool_trace": tool_trace,
                "total_tokens": total_tokens,
            }

        # 逐一执行本轮大模型开出的所有工具申请单（支持单轮并行调多个工具）
        for tool_call in tool_calls:
            func_name = tool_call["function"]["name"]
            args = json.loads(tool_call["function"]["arguments"])
            tool_trace.append({"step": step, "tool": func_name, "args": args})
            print(f"[第 {step} 轮] 调用工具：{func_name}，参数：{args}")

            tool_result = dispatch_tool(func_name, args)

            # 下面这行故意埋了 1 处 OpenAI 协议暗坑（先运行看报错里的提示，再把 role 修对！）
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": tool_result,
            })

    return {
        "question": question,
        "answer": f"已达到最大思考轮数上限（{max_steps} 轮），安全终止。",
        "steps": max_steps,
        "tool_trace": tool_trace,
        "total_tokens": total_tokens,
    }


if __name__ == "__main__":
    complex_q = "帮我查一下华东包装历史上出过几次错？按公司制度，重复SKU和普通格式错误分别最晚几小时必须回复？"
    res = run_wms_agent(complex_q)
    print("\n=== Agent 最终决策汇报 ===")
    print(res["answer"])
    print(f"\n（共思考 {res['steps']} 轮，调用工具 {len(res['tool_trace'])} 次，总消耗 {res['total_tokens']} tokens）")