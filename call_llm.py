import json
import os
import requests


def load_env(path=".env"):
    """读取本地 .env 文件"""
    with open(path, mode="r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip()


load_env()
api_key = os.environ["OPENAI_API_KEY"]
base_url = os.environ["OPENAI_BASE_URL"]
model = os.environ["OPENAI_MODEL"]

url = f"{base_url}/chat/completions"
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json",
}
payload = {
    "model": model,
    "messages": [
        {"role": "system", "content": "你是一名资深仓库管理专家，回答控制在 50 字以内。"},
        {"role": "user", "content": "入库单出现重复 SKU 时，仓管员第一步该做什么？"},
    ],
    "temperature": 0.2,
}
proxies = {
    "http": "http://127.0.0.1:7890",
    "https": "http://127.0.0.1:7890",
}

resp = requests.post(url, headers=headers, json=payload, proxies=proxies, timeout=30)
print(f"HTTP 状态码：{resp.status_code}")
data = resp.json()

if resp.status_code != 200:
    print("请求失败，服务器返回：")
    print(json.dumps(data, ensure_ascii=False, indent=2))
else:
    print("原始返回结构：")
    print(json.dumps(data, ensure_ascii=False, indent=2))
    reply = data["choices"][0]["message" ]["content"]
    print(f"\n大模型回复：{reply}")