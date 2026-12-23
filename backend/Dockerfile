# ===== DeepSeek 聊天应用 · 后端镜像 =====
# 基础镜像：Python 3.13 slim（Debian），体积小
FROM python:3.13-slim

# 工作目录
WORKDIR /app

# 先拷贝依赖清单并安装 —— 利用 Docker 层缓存，代码变更时无需重装依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 拷贝应用代码（.dockerignore 已排除 .env 等敏感/无关文件）
COPY app ./app

# 服务端口
EXPOSE 8000

# 启动 FastAPI（Uvicorn ASGI 服务器）
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]