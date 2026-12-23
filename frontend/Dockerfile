# ===== DeepSeek 聊天应用 · 前端镜像（多阶段构建）=====

# ---------- 阶段 1：构建 React 应用 ----------
FROM node:20-alpine AS build

WORKDIR /app

# 先拷贝依赖清单并安装（利用层缓存；npm ci 依据 lockfile 保证可复现构建）
COPY package*.json ./
RUN npm ci --no-audit --no-fund

# 拷贝源码并构建生产包（产出 /app/dist）
COPY . .
RUN npm run build

# ---------- 阶段 2：Nginx 托管静态资源 + 反向代理 /api ----------
FROM nginx:alpine

# 拷贝构建产物到 Nginx 默认站点目录
COPY --from=build /app/dist /usr/share/nginx/html

# 自定义 Nginx 配置：SPA 路由 + /api 反向代理到 backend 容器（SSE 流式友好）
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]