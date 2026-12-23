import { useCallback, useEffect, useState } from 'react'
import AuthPage from './AuthPage.jsx'
import Sidebar from './components/Sidebar.jsx'
import ChatWindow from './components/ChatWindow.jsx'
import { api, setStoredToken, streamChat } from './api.js'

/**
 * 应用入口：登录态门控。
 * - 启动时用本地 token 调 /api/auth/me 校验；
 * - 未登录/过期 → 渲染 AuthPage；已登录 → 渲染 ChatApp。
 */
export default function App() {
  const [user, setUser] = useState(null)
  const [checking, setChecking] = useState(true)

  useEffect(() => {
    let cancelled = false
    api
      .me()
      .then((u) => {
        if (!cancelled) setUser(u)
      })
      .catch(() => {
        setStoredToken('') // token 缺失/无效/过期 → 清除
      })
      .finally(() => {
        if (!cancelled) setChecking(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  const handleLogout = useCallback(() => {
    setStoredToken('')
    setUser(null)
  }, [])

  if (checking) {
    return <div className="loading-screen">加载中…</div>
  }
  if (!user) {
    return <AuthPage onLogin={setUser} />
  }
  return <ChatApp user={user} onLogout={handleLogout} />
}

/** 已登录后的聊天主应用 */
function ChatApp({ user, onLogout }) {
  const [conversations, setConversations] = useState([])
  const [currentId, setCurrentId] = useState(null)
  const [messages, setMessages] = useState([])
  const [streaming, setStreaming] = useState(false)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(true)
  const [model, setModel] = useState('deepseek-chat') // 逻辑模型：chat / reasoner
  const [models, setModels] = useState([]) // 后端下发的可选模型（含实际模型名标签）
  const [webSearch, setWebSearch] = useState(false) // 联网搜索开关

  // 拉取可用模型列表（失败时 SettingsBar 回退静态选项）
  useEffect(() => {
    api
      .listModels()
      .then(setModels)
      .catch(() => {})
  }, [])

  // 统一错误处理：401 → 退出登录；其他 → 显示错误条
  const handleError = useCallback(
    (e, prefix = '') => {
      if (e.unauthorized) {
        onLogout()
        return
      }
      setError(`${prefix}${e.message}`)
    },
    [onLogout],
  )

  const refreshConversations = useCallback(async () => {
    try {
      setConversations(await api.listConversations())
    } catch (e) {
      handleError(e, '加载会话列表失败：')
    }
  }, [handleError])

  // 初始加载会话列表
  useEffect(() => {
    refreshConversations().finally(() => setLoading(false))
  }, [refreshConversations])

  // 切换会话时加载其历史消息
  useEffect(() => {
    if (currentId == null) {
      setMessages([])
      return
    }
    let cancelled = false
    api
      .listMessages(currentId)
      .then((msgs) => {
        if (!cancelled) setMessages(msgs)
      })
      .catch((e) => {
        if (!cancelled) handleError(e, '加载消息失败：')
      })
    return () => {
      cancelled = true
    }
  }, [currentId, handleError])

  const handleNewConversation = async () => {
    try {
      const conv = await api.createConversation()
      setError(null)
      setCurrentId(conv.id)
      await refreshConversations()
    } catch (e) {
      handleError(e, '创建会话失败：')
    }
  }

  const handleDelete = async (id) => {
    try {
      await api.deleteConversation(id)
      if (currentId === id) {
        setCurrentId(null)
        setMessages([])
      }
      await refreshConversations()
      setError(null)
    } catch (e) {
      handleError(e, '删除会话失败：')
    }
  }

  const handleRename = async (id, title) => {
    try {
      await api.renameConversation(id, title)
      await refreshConversations()
      setError(null)
    } catch (e) {
      handleError(e, '重命名失败：')
    }
  }

  const handleSend = async (text) => {
    setError(null)

    // 没有当前会话时先自动创建
    let convId = currentId
    if (convId == null) {
      try {
        const conv = await api.createConversation()
        convId = conv.id
        setCurrentId(convId)
        await refreshConversations()
      } catch (e) {
        handleError(e, '创建会话失败：')
        return
      }
    }

    // 乐观更新：立即插入用户消息与空的 AI 回复气泡
    const now = new Date().toISOString()
    const assistantPlaceholder = {
      id: `tmp-a-${Date.now()}`,
      role: 'assistant',
      content: '',
      reasoning: '', // R1 深度思考过程（流式累积）
      searchStatus: null, // searching / search_failed / null
      searchQuery: '',
      sources: [], // 联网搜索来源
      created_at: now,
    }
    setMessages((prev) => [
      ...prev,
      { id: `tmp-u-${Date.now()}`, role: 'user', content: text, created_at: now },
      assistantPlaceholder,
    ])
    setStreaming(true)

    let acc = '' // 跨 token 回调累积 AI 回复全文
    let reasoningAcc = '' // 跨回调累积 R1 思考过程
    try {
      await streamChat(convId, text, {
        model,
        webSearch,
        onStatus: (status, detail) => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantPlaceholder.id
                ? {
                    ...m,
                    searchStatus: status,
                    searchQuery: status === 'searching' ? detail : m.searchQuery,
                  }
                : m,
            ),
          )
        },
        onSources: (sources) => {
          setMessages((prev) =>
            prev.map((m) => (m.id === assistantPlaceholder.id ? { ...m, sources } : m)),
          )
        },
        onReasoning: (chunk) => {
          reasoningAcc += chunk
          const snapshot = reasoningAcc
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantPlaceholder.id ? { ...m, reasoning: snapshot } : m,
            ),
          )
        },
        onToken: (token) => {
          acc += token
          const snapshot = acc
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantPlaceholder.id ? { ...m, content: snapshot } : m,
            ),
          )
        },
      })
    } catch (e) {
      if (e.unauthorized) {
        handleError(e)
        setStreaming(false)
        return
      }
      setError(e.message)
      // 后端在失败时已回滚用户消息，重新拉取服务端真实状态
      try {
        setMessages(await api.listMessages(convId))
      } catch {
        /* 拉取失败时保留当前界面 */
      }
    } finally {
      setStreaming(false)
      await refreshConversations()
    }
  }

  return (
    <div className="app">
      <Sidebar
        conversations={conversations}
        currentId={currentId}
        loading={loading}
        user={user}
        onSelect={setCurrentId}
        onNew={handleNewConversation}
        onDelete={handleDelete}
        onRename={handleRename}
        onLogout={onLogout}
      />
      <ChatWindow
        messages={messages}
        streaming={streaming}
        error={error}
        models={models}
        model={model}
        onModelChange={setModel}
        webSearch={webSearch}
        onWebSearchChange={setWebSearch}
        onSend={handleSend}
        onClearError={() => setError(null)}
      />
    </div>
  )
}