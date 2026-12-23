import { useCallback, useEffect, useState } from 'react'
import Sidebar from './components/Sidebar.jsx'
import ChatWindow from './components/ChatWindow.jsx'
import { api, streamChat } from './api.js'

export default function App() {
  const [conversations, setConversations] = useState([])
  const [currentId, setCurrentId] = useState(null)
  const [messages, setMessages] = useState([])
  const [streaming, setStreaming] = useState(false)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(true)

  const refreshConversations = useCallback(async () => {
    try {
      setConversations(await api.listConversations())
    } catch (e) {
      setError(`加载会话列表失败：${e.message}`)
    }
  }, [])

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
        if (!cancelled) setError(`加载消息失败：${e.message}`)
      })
    return () => {
      cancelled = true
    }
  }, [currentId])

  const handleNewConversation = async () => {
    try {
      const conv = await api.createConversation()
      setError(null)
      setCurrentId(conv.id)
      await refreshConversations()
    } catch (e) {
      setError(`创建会话失败：${e.message}`)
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
      setError(`删除会话失败：${e.message}`)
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
        setError(`创建会话失败：${e.message}`)
        return
      }
    }

    // 乐观更新：立即插入用户消息与空的 AI 回复气泡
    const now = new Date().toISOString()
    const assistantPlaceholder = {
      id: `tmp-a-${Date.now()}`,
      role: 'assistant',
      content: '',
      created_at: now,
    }
    setMessages((prev) => [
      ...prev,
      { id: `tmp-u-${Date.now()}`, role: 'user', content: text, created_at: now },
      assistantPlaceholder,
    ])
    setStreaming(true)

    let acc = '' // 跨 token 回调累积 AI 回复全文
    try {
      await streamChat(convId, text, {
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
        onSelect={setCurrentId}
        onNew={handleNewConversation}
        onDelete={handleDelete}
      />
      <ChatWindow
        messages={messages}
        streaming={streaming}
        error={error}
        onSend={handleSend}
        onClearError={() => setError(null)}
      />
    </div>
  )
}