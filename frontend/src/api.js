// API 客户端：REST 请求 + SSE 流式聊天
// 统一使用相对路径 /api，开发环境由 Vite proxy、生产环境由 Nginx 转发到后端

const BASE = '/api'

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    let detail = `请求失败（HTTP ${res.status}）`
    try {
      const body = await res.json()
      if (body.detail) detail = body.detail
    } catch {
      /* 忽略非 JSON 错误体 */
    }
    throw new Error(detail)
  }
  return res.status === 204 ? null : res.json()
}

export const api = {
  health: () => request('/health'),
  listConversations: () => request('/conversations'),
  createConversation: (title) =>
    request('/conversations', {
      method: 'POST',
      body: JSON.stringify(title ? { title } : {}),
    }),
  deleteConversation: (id) => request(`/conversations/${id}`, { method: 'DELETE' }),
  listMessages: (id) => request(`/conversations/${id}/messages`),
}

/**
 * 发送聊天消息并消费 SSE 流。
 * @param {number} conversationId 会话 ID
 * @param {string} message 用户消息
 * @param {{onToken?: (token: string) => void, onDone?: () => void}} callbacks
 * 流中出现 {"error": "..."} 事件时抛出 Error。
 */
export async function streamChat(conversationId, message, { onToken, onDone } = {}) {
  const res = await fetch(`${BASE}/conversations/${conversationId}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message }),
  })
  if (!res.ok) {
    let detail = `请求失败（HTTP ${res.status}）`
    try {
      const body = await res.json()
      if (body.detail) detail = body.detail
    } catch {
      /* 忽略非 JSON 错误体 */
    }
    throw new Error(detail)
  }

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
          if (parsed.error) throw new Error(parsed.error)
          if (parsed.token) onToken?.(parsed.token)
        }
      }
    }
    onDone?.()
  } finally {
    reader.cancel().catch(() => {})
  }
}