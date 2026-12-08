# env_utils.py —— 公共环境配置与代理读取工具（内含 1 处真实暗坑，请找出并修复）

def load_env(filepath=".env"):
    # 从本地 .env 文件读取键值对配置，返回字典
    config = {}
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            config[key.strip()] = value.strip()
    return config


def get_proxies(config):
    # 从配置字典中读取可选代理；如果 .env 里根本没写 HTTP_PROXY 这一行，应该返回 None 表示直连
    proxy_url = (config.get("HTTP_PROXY") or "").strip()
    if not proxy_url:
        return None
    return {
        "http": proxy_url,
        "https": proxy_url,
    }