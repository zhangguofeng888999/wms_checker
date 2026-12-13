# Dockerfile —— wms_checker 企业级容器打包图纸（内含 1 处真实网络暗坑，请找出并修复）
FROM python:3.12-slim

# 关闭 Python 输出缓冲，保证容器日志实时打印（等价于全局 flush=True）
ENV PYTHONUNBUFFERED=1

# 在容器里创建工作目录 /app
WORKDIR /app

# 第 1 层：先单独复制依赖清单并安装（利用分层缓存，改业务代码不重装依赖）
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 第 2 层：再复制业务代码（.dockerignore 会自动挡掉 .env 和 .venv）
COPY . .

# 声明容器对外提供服务的端口
EXPOSE 8001

# 启动 FastAPI 服务
CMD ["uvicorn", "api_server:app", "--host", "0.0.0.0", "--port", "8001"]