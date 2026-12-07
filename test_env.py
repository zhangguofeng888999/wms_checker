import os


def load_env(path=".env"):
    """读取本地 .env 文件并写入当前进程环境变量"""
    with open(path, mode="r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip()


load_env()
api_key = os.environ.get("OPENAI_API_KEY", "")
base_url = os.environ.get("OPENAI_BASE_URL", "")
model = os.environ.get("OPENAI_MODEL", "")

print(f"接口地址：{base_url}")
print(f"选用模型：{model}")
print(f"密钥脱敏预览：{api_key[:7]}****（总长度：{len(api_key)}）") 