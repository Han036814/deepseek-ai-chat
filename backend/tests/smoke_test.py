"""后端 API 集成冒烟测试（SQLite 替身，无需 MySQL / API Key）。

运行方式（backend 目录下）：
    .venv/Scripts/python.exe tests/smoke_test.py

覆盖：健康检查、注册、重复注册、参数校验、登录、错误密码、不存在用户、
     me、未认证/伪造 token 拒绝、会话 CRUD、用户数据隔离、
     聊天错误路径（无 Key → SSE error 事件 + 用户消息回滚）、删除会话。
"""

import os
import sys

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BACKEND_DIR, "test_smoke.db")

# 必须在导入 app 之前设置：SQLite 替身 + 强制空 API Key（环境变量优先于 .env 文件）
os.environ["DATABASE_URL"] = f"sqlite:///{DB_PATH.replace(os.sep, '/')}"
os.environ["JWT_SECRET"] = "smoke-test-secret-key-0123456789abcdef"  # HS256 要求 ≥32 字节
os.environ["DEEPSEEK_API_KEY"] = ""

sys.path.insert(0, BACKEND_DIR)

# 删除旧测试库，保证每次运行从干净状态开始
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)

from sqlalchemy import event  # noqa: E402

from app.database import engine  # noqa: E402

# SQLite 需显式开启外键约束，以模拟 MySQL 的 ON DELETE CASCADE 行为
if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_conn, _record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

PASSED = 0
FAILED = 0


def check(name: str, condition: bool, extra: str = ""):
    global PASSED, FAILED
    if condition:
        PASSED += 1
        print(f"  PASS  {name}")
    else:
        FAILED += 1
        print(f"  FAIL  {name}  {extra}")


def run_tests(client: TestClient):
    print("== 基础 ==")
    r = client.get("/api/health")
    check("GET /api/health → 200 ok", r.status_code == 200 and r.json().get("status") == "ok", r.text[:100])

    r = client.get("/api/models")
    check(
        "GET /api/models → 2 个逻辑模型",
        r.status_code == 200
        and len(r.json()) == 2
        and {m["id"] for m in r.json()} == {"deepseek-chat", "deepseek-reasoner"},
        r.text[:150],
    )

    print("== 注册 / 登录 ==")
    r = client.post("/api/auth/register", json={"username": "smoke_user", "password": "pass123456"})
    check("注册成功 → 201 + access_token", r.status_code == 201 and "access_token" in r.json(), f"{r.status_code} {r.text[:120]}")
    token = r.json().get("access_token", "")

    r = client.post("/api/auth/register", json={"username": "smoke_user", "password": "pass123456"})
    check("重复用户名注册 → 400", r.status_code == 400, f"{r.status_code}")

    r = client.post("/api/auth/register", json={"username": "ab", "password": "123"})
    check("用户名过短/密码过短 → 422", r.status_code == 422, f"{r.status_code}")

    r = client.post("/api/auth/login", json={"username": "smoke_user", "password": "pass123456"})
    check("登录成功 → 200 + access_token", r.status_code == 200 and "access_token" in r.json(), f"{r.status_code}")

    r = client.post("/api/auth/login", json={"username": "smoke_user", "password": "wrongpass"})
    check("错误密码 → 401", r.status_code == 401, f"{r.status_code}")

    r = client.post("/api/auth/login", json={"username": "no_such_user", "password": "pass123456"})
    check("不存在用户 → 401", r.status_code == 401, f"{r.status_code}")

    headers = {"Authorization": f"Bearer {token}"}
    r = client.get("/api/auth/me", headers=headers)
    check("me → 返回正确用户名", r.status_code == 200 and r.json().get("username") == "smoke_user", f"{r.status_code} {r.text[:120]}")

    r = client.get("/api/auth/me")
    check("me 无 token → 401", r.status_code == 401, f"{r.status_code}")

    r = client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.token.here"})
    check("me 伪造 token → 401", r.status_code == 401, f"{r.status_code}")

    print("== 会话管理（需认证） ==")
    r = client.get("/api/conversations")
    check("未认证列会话 → 401", r.status_code == 401, f"{r.status_code}")

    r = client.post("/api/conversations", headers=headers, json={})
    check("创建会话 → 201", r.status_code == 201, f"{r.status_code} {r.text[:120]}")
    conv_id = r.json().get("id")

    r = client.get("/api/conversations", headers=headers)
    check("会话列表 → 1 个会话", r.status_code == 200 and len(r.json()) == 1, r.text[:150])

    print("== 会话重命名 ==")
    r = client.put(f"/api/conversations/{conv_id}", headers=headers, json={"title": "我的新标题"})
    check("重命名本人会话 → 200 + 新标题", r.status_code == 200 and r.json().get("title") == "我的新标题", f"{r.status_code} {r.text[:120]}")

    r = client.put(f"/api/conversations/{conv_id}", headers=headers, json={"title": ""})
    check("空标题重命名 → 422", r.status_code == 422, f"{r.status_code}")

    print("== 用户数据隔离 ==")
    r = client.post("/api/auth/register", json={"username": "other_user", "password": "pass123456"})
    check("第二个用户注册成功", r.status_code == 201, f"{r.status_code}")
    other_headers = {"Authorization": f"Bearer {r.json().get('access_token', '')}"}

    r = client.get("/api/conversations", headers=other_headers)
    check("其他用户看不到本人会话（0 个）", r.status_code == 200 and len(r.json()) == 0, r.text[:150])

    r = client.get(f"/api/conversations/{conv_id}/messages", headers=other_headers)
    check("其他用户读他人会话消息 → 404", r.status_code == 404, f"{r.status_code}")

    r = client.delete(f"/api/conversations/{conv_id}", headers=other_headers)
    check("其他用户删他人会话 → 404", r.status_code == 404, f"{r.status_code}")

    r = client.put(f"/api/conversations/{conv_id}", headers=other_headers, json={"title": "被篡改"})
    check("其他用户重命名他人会话 → 404", r.status_code == 404, f"{r.status_code}")

    r = client.get("/api/conversations", headers=headers)
    check("他人篡改无效，原标题保持", r.status_code == 200 and r.json()[0].get("title") == "我的新标题", r.text[:150])

    r = client.post(f"/api/conversations/{conv_id}/chat", headers=other_headers, json={"message": "你好"})
    check("其他用户向他人会话发消息 → 404", r.status_code == 404, f"{r.status_code}")

    print("== 模型切换 ==")
    r = client.post(f"/api/conversations/{conv_id}/chat", headers=headers, json={"message": "你好", "model": "gpt-4"})
    check("非法模型 → 400", r.status_code == 400, f"{r.status_code} {r.text[:120]}")

    print("== 聊天错误路径（未配置 API Key） ==")
    r = client.post(f"/api/conversations/{conv_id}/chat", headers=headers, json={"message": "你好"})
    check("聊天请求 → 200（SSE 流）", r.status_code == 200, f"{r.status_code} {r.text[:120]}")
    check("SSE 流包含 error 事件（未配置 Key）", '"error"' in r.text, r.text[:200])

    r = client.post(f"/api/conversations/{conv_id}/chat", headers=headers, json={"message": "你好", "model": "deepseek-reasoner"})
    check("合法模型 R1 → 200 SSE（无 Key 时 error 事件）", r.status_code == 200 and '"error"' in r.text, f"{r.status_code} {r.text[:120]}")

    r = client.post(f"/api/conversations/{conv_id}/chat", headers=headers, json={"message": "你好", "web_search": True})
    check("web_search 参数被接受 → 200 SSE（无 Key 时 error 事件）", r.status_code == 200 and '"error"' in r.text, f"{r.status_code} {r.text[:120]}")

    r = client.get(f"/api/conversations/{conv_id}/messages", headers=headers)
    check("失败后用户消息已回滚（0 条）", r.status_code == 200 and len(r.json()) == 0, r.text[:150])

    r = client.post(f"/api/conversations/{conv_id}/chat", headers=headers, json={"message": "   "})
    check("空白消息 → 422（min_length=1 校验 strip 前仍拒绝纯空格？见下）", r.status_code in (400, 422), f"{r.status_code}")

    print("== 删除会话 ==")
    r = client.delete(f"/api/conversations/{conv_id}", headers=headers)
    check("删除本人会话 → 204", r.status_code == 204, f"{r.status_code}")

    r = client.get(f"/api/conversations/{conv_id}/messages", headers=headers)
    check("已删除会话 → 404", r.status_code == 404, f"{r.status_code}")

    r = client.get("/api/conversations", headers=headers)
    check("删除后列表为空", r.status_code == 200 and len(r.json()) == 0, r.text[:150])


def main() -> int:
    # with 语句确保触发 lifespan（启动自动建表）
    with TestClient(app) as client:
        run_tests(client)

    print()
    print(f"结果: {PASSED} 通过, {FAILED} 失败")

    # 释放连接池后再删除测试库（Windows 下文件被占用会导致删除失败）
    engine.dispose()
    try:
        if os.path.exists(DB_PATH):
            os.remove(DB_PATH)
    except PermissionError:
        print(f"提示: 测试库文件暂时被占用，未删除（{DB_PATH}），可手动清理")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())