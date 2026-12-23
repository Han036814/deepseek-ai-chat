// API 客户端：REST 请求 + SSE 流式聊天（自动附加 JWT 认证头）
// 统一使用相对路径 /api，开发环境由 Vite proxy、生产环境由 Nginx 转发到后端

const BASE = '/api'

const TOKEN_KEY = 'token'

export function getStoredToken() {
  try {
    return localStorage.getItem(TOKEN_KEY) || ''
  } catch {
    return ''
  }
}

export function setStoredToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    /* localStorage 不可用（隐私模式等）时忽略 */
  }
}

/** 携带状态码的 API 错误；unauthorized=true 表示登录态失效 */
export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.unauthorized = status === 401
  }
}

async function parseError(res) {
  let detail = `请求失败（HTTP ${res.status}）`
  try {
    const body = await res.json()
    if (typeof body.detail === 'string') {
      detail = body.detail
    } else if (Array.isArray(body.detail) && body.detail.length > 0) {
      // FastAPI 422 校验错误：取第一条提示
      const first = body.detail[0]
      detail = first.msg ? `${first.loc?.slice(1).join('.') || '参数'}: ${first.msg}` : detail
    }
  } catch {
    /* 非 JSON 错误体 */
  }
  return new ApiError(detail, res.status)
}

function authHeaders() {
  const token = getStoredToken()
  return {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  }
}

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, { headers: authHeaders(), ...options })
  if (!res.ok) throw await parseError(res)
  return res.status === 204 ? null : res.json()
}

export const api = {
  health: () => request('/health'),
  listModels: () => request('/models'),

  // ===== 认证 =====
  register: (username, password) =>
    request('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),
  login: (username, password) =>
    request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),
  me: () => request('/auth/me'),

  // ===== 会话 =====
  listConversations: () => request('/conversations'),
  createConversation: (title) =>
    request('/conversations', {
      method: 'POST',
      body: JSON.stringify(title ? { title } : {}),
    }),
  deleteConversation: (id) => request(`/conversations/${id}`, { method: 'DELETE' }),
  renameConversation: (id, title) =>
    request(`/conversations/${id}`, {
      method: 'PUT',
      body: JSON.stringify({ title }),
    }),
  listMessages: (id) => request(`/conversations/${id}/messages`),
}

/**
 * 发送聊天消息并消费 SSE 流。
 * @param {number} conversationId 会话 ID
 * @param {string} message 用户消息
 * @param {{model?: string, webSearch?: boolean,
 *          onToken?: (token: string) => void,
 *          onReasoning?: (text: string) => void,
 *          onStatus?: (status: string, detail: string) => void,
 *          onSources?: (sources: Array) => void,
 *          onDone?: () => void}} callbacks
 *   onToken      正文增量（{"token": "..."} 事件）
 *   onReasoning  R1 深度思考增量（{"reasoning": "..."} 事件）
 *   onStatus     搜索状态（{"status": "searching"|"search_failed", ...} 事件）
 *   onSources    搜索来源（{"sources": [...]} 事件）
 * 流中出现 {"error": "..."} 事件或 HTTP 非 2xx 时抛出 ApiError。
 */
export async function streamChat(
  conversationId,
  message,
  { model, webSearch, onToken, onReasoning, onStatus, onSources, onDone } = {},
) {
  const res = await fetch(`${BASE}/conversations/${conversationId}/chat`, {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({
      message,
      ...(model ? { model } : {}),
      web_search: Boolean(webSearch),
    }),
  })
  if (!res.ok) throw await parseError(res)

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })

      // SSE 事件以空行（\n\n）分隔，处理跨 chunk 的不完整事件
      let boundary
      while ((boundary = buffer.indexOf('\n\n')) !== -1) {
        const rawEvent = buffer.slice(0, boundary)
        buffer = buffer.slice(boundary + 2)
        for (const line of rawEvent.split('\n')) {
          if (!line.startsWith('data:')) continue
          const data = line.slice(5).trim()
          if (data === '[DONE]') {
            onDone?.()
            return
          }
          let parsed
          try {
            parsed = JSON.parse(data)
          } catch {
            continue // 跳过无法解析的片段
          }
          if (parsed.error) throw new ApiError(parsed.error, 200)
          if (parsed.token) onToken?.(parsed.token)
          if (parsed.reasoning) onReasoning?.(parsed.reasoning)
          if (parsed.sources) onSources?.(parsed.sources)
          if (parsed.status) onStatus?.(parsed.status, parsed.query || parsed.reason || '')
        }
      }
    }
    onDone?.()
  } finally {
    reader.cancel().catch(() => {})
  }
}