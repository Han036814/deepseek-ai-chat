# -*- coding: utf-8 -*-
"""真实端到端测试：调用真实 LLM 服务（读取 backend/.env 配置）+ SQLite 替身。

运行方式（backend 目录下）：
    .venv/Scripts/python.exe tests/live_chat_test.py

前置条件：backend/.env 中 DEEPSEEK_API_KEY 已填写有效 Key（DeepSeek 官方或百炼均可）。
覆盖链路：注册/登录 → 快速聊天（token 流 + 落库）→ 深度思考（reasoning 流 + 落库）
        → 联网搜索（searching/sources 事件 + 正文继续流式）。
注意：会产生少量真实 API 调用费用（约几分钱），需要外网。
"""

import json
import os
import sys

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_PATH = os.path.join(BACKEND_DIR, ".env")
DB_PATH = os.path.join(BACKEND_DIR, "test_live.db")


def load_env_file(path):
    """极简 .env 解析（仅本测试用）。"""
    env = {}
    if not os.path.exists(path):
        return env
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return env


file_env = load_env_file(ENV_PATH)

# 必须在导入 app 之前设置环境变量（优先级高于 .env 文件由 pydantic-settings 保证）
os.environ["DATABASE_URL"] = f"sqlite:///{DB_PATH.replace(os.sep, '/')}"
os.environ["JWT_SECRET"] = "live-test-secret-key-0123456789abcdef"

api_key = file_env.get("DEEPSEEK_API_KEY", "")
if not api_key or api_key.startswith("sk-xxxx"):
    print("[停止] 请先在 backend/.env 中填写有效的 DEEPSEEK_API_KEY")
    sys.exit(1)

os.environ["DEEPSEEK_API_KEY"] = api_key
os.environ["DEEPSEEK_BASE_URL"] = file_env.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
os.environ["MODEL_CHAT"] = file_env.get("MODEL_CHAT", "deepseek-chat")
os.environ["MODEL_REASONER"] = file_env.get("MODEL_REASONER", "deepseek-reasoner")

if os.path.exists(DB_PATH):
    os.remove(DB_PATH)

sys.path.insert(0, BACKEND_DIR)

from fastapi.testclient import TestClient  # noqa: E402

from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402

PASSED = 0
FAILED = 0


def check(name, condition, extra=""):
    global PASSED, FAILED
    if condition:
        PASSED += 1
        print(f"  PASS  {name}")
    else:
        FAILED += 1
        print(f"  FAIL  {name}  {extra}")


def parse_sse(text):
    """解析 SSE 响应体为事件列表；[DONE] 记为 {'done': True}。"""
    events = []
    for block in text.split("\n\n"):
        for line in block.split("\n"):
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                events.append({"done": True})
                continue
            try:
                events.append(json.loads(data))
            except json.JSONDecodeError:
                continue
    return events


def events_of(events, key):
    return [e[key] for e in events if key in e]


def run(client):
    headers_all = {}

    print("== 认证 ==")
    r = client.post("/api/auth/register", json={"username": "live_tester", "password": "live123456"})
    check("注册成功 → 201", r.status_code == 201, f"{r.status_code} {r.text[:100]}")
    headers_all = {"Authorization": f"Bearer {r.json().get('access_token', '')}"}

    r = client.post("/api/conversations", headers=headers_all, json={})
    check("创建会话 → 201", r.status_code == 201, f"{r.status_code}")
    conv_id = r.json().get("id")

    print(f"== 快速聊天（模型映射: deepseek-chat -> {os.environ['MODEL_CHAT']}）==")
    r = client.post(
        f"/api/conversations/{conv_id}/chat",
        headers=headers_all,
        json={"message": "1+1等于几？只回答数字，不要解释。", "model": "deepseek-chat"},
    )
    check("HTTP 200（SSE）", r.status_code == 200, f"{r.status_code} {r.text[:200]}")
    events = parse_sse(r.text)
    tokens = [t for t in events_of(events, "token") if t]
    content = "".join(tokens)
    check("收到 token 流（>0 块）", len(tokens) > 0, r.text[:200])
    check("回复内容非空", len(content.strip()) > 0, f"content={content[:50]!r}")
    check("以 [DONE] 正常结束", any(e.get("done") for e in events), r.text[-100:])
    check("无 error 事件", not any("error" in e for e in events), r.text[:300])

    r = client.get(f"/api/conversations/{conv_id}/messages", headers=headers_all)
    msgs = r.json()
    check("消息落库（user+assistant 共2条）", len(msgs) == 2, f"got {len(msgs)}")
    check(
        "assistant 回复已持久化且非空",
        len(msgs) == 2 and msgs[1]["role"] == "assistant" and len(msgs[1]["content"]) > 0,
        str(msgs)[:150],
    )

    print(f"== 深度思考（模型映射: deepseek-reasoner -> {os.environ['MODEL_REASONER']}）==")
    r = client.post(
        f"/api/conversations/{conv_id}/chat",
        headers=headers_all,
        json={"message": "9乘9等于几？只回答数字。", "model": "deepseek-reasoner"},
    )
    check("HTTP 200（SSE）", r.status_code == 200, f"{r.status_code} {r.text[:200]}")
    events = parse_sse(r.text)
    reasoning = [x for x in events_of(events, "reasoning") if x]
    tokens = [t for t in events_of(events, "token") if t]
    check("收到 reasoning 思考流（>0 块）", len(reasoning) > 0, r.text[:300])
    check("思考后正文正常输出", len(tokens) > 0 and "".join(tokens).strip() != "", r.text[:200])
    check("以 [DONE] 正常结束", any(e.get("done") for e in events), r.text[-100:])

    r = client.get(f"/api/conversations/{conv_id}/messages", headers=headers_all)
    msgs = r.json()
    last = msgs[-1] if msgs else {}
    check(
        "思考过程已持久化（reasoning 字段非空）",
        last.get("role") == "assistant" and last.get("reasoning") and len(last["reasoning"]) > 0,
        f"reasoning={str(last.get('reasoning'))[:60]!r}",
    )

    print("== 联网搜索 ==")
    r = client.post(
        f"/api/conversations/{conv_id}/chat",
        headers=headers_all,
        json={"message": "最近有什么科技新闻？", "web_search": True, "model": "deepseek-chat"},
    )
    check("HTTP 200（SSE）", r.status_code == 200, f"{r.status_code} {r.text[:200]}")
    events = parse_sse(r.text)
    statuses = events_of(events, "status")
    sources = events_of(events, "sources")
    check("出现 searching 状态事件", "searching" in statuses, str(statuses))
    if sources and len(sources[0]) > 0:
        check("返回搜索来源（>0 条）", len(sources[0]) > 0, str(sources[0])[:100])
    else:
        check("搜索失败时发出 search_failed 降级事件", "search_failed" in statuses, str(statuses))
    tokens = [t for t in events_of(events, "token") if t]
    check("搜索后正文仍正常流式输出", len(tokens) > 0, r.text[:200])
    check("以 [DONE] 正常结束", any(e.get("done") for e in events), r.text[-100:])

    print("== 历史完整性 ==")
    r = client.get(f"/api/conversations/{conv_id}/messages", headers=headers_all)
    msgs = r.json()
    check("三轮对话共 6 条消息落库", len(msgs) == 6, f"got {len(msgs)}")
    check("历史消息含 reasoning 字段（普通轮为 null）", all("reasoning" in m for m in msgs), str(msgs)[:100])


def main():
    with TestClient(app) as client:
        run(client)

    print()
    print(f"结果: {PASSED} 通过, {FAILED} 失败")

    engine.dispose()
    try:
        if os.path.exists(DB_PATH):
            os.remove(DB_PATH)
    except PermissionError:
        print(f"提示: 测试库文件被占用未删除（{DB_PATH}），可手动清理")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())