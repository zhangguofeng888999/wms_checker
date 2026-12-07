import json
import os
import requests


def load_env(path=".env"):
    """读取本地 .env 文件并写入环境变量"""
    with open(path, mode="r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip()


def generate_urgent_notice(error_json_path, output_md_path):
    """读取异常 JSON，调用大模型生成按供应商分组的中文整改催办单"""
    with open(error_json_path, mode="r", encoding="utf-8") as f:
        errors = json.load(f)

    if not errors:
        print("本次入库无异常记录，无需生成催办单。")
        return

    errors_text = json.dumps(errors, ensure_ascii=False, indent=2)

    load_env()
    url = f"{os.environ['OPENAI_BASE_URL']}/chat/completions"
    headers = {
        "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": os.environ["OPENAI_MODEL"],
        "temperature": 0.2,
        "messages": [
            {
                "role": "system",
                "content": (
                    "你是资深仓库主管助理。严格根据提供的异常记录，按供应商分组生成正式的中文"
                    "《入库异常整改催办单》（Markdown 格式），每组列出货号、品名、异常原因与整改要求。"
                    "严禁编造任何未提供的商品、数量或供应商信息。"
                ),
            },
            {
                "role": "user",
                "content": "请根据入库异常记录，按供应商分组生成中文《入库异常整改催办单》。"
                f"请根据以下入库异常记录，按供应商分组生成中文《入库异常整改催办单》：\n\n{errors_text}"
            },
        ],
    }
    proxies = {
        "http": "http://127.0.0.1:7890",
        "https": "http://127.0.0.1:7890",
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, proxies=proxies, timeout=30)
        data = resp.json()
    except requests.exceptions.RequestException as e:
        print(f"网络请求失败（请检查代理节点或网络）：{e}")
        return

    if resp.status_code != 200:
        print(f"接口返回异常（状态码 {resp.status_code}）：{data}")
        return

    notice_md = data["choices"][0]["message"]["content"]
    total_tokens = data["usage"]["total_tokens"]

    with open(output_md_path, mode="w", encoding="utf-8") as f:
        f.write(notice_md)

    print(f"催办单已生成：{output_md_path}（本次消耗 {total_tokens} tokens）")


generate_urgent_notice("error_report.json", "urgent_notice.md")