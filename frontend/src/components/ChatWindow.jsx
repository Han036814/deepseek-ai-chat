import { useEffect, useRef } from 'react'
import MessageBubble from './MessageBubble.jsx'
import InputBar from './InputBar.jsx'

export default function ChatWindow({ messages, streaming, error, onSend, onClearError }) {
  const bottomRef = useRef(null)

  // 新消息 / 流式更新时滚动到底部
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, streaming])

  return (
    <main className="chat-window">
      {error && (
        <div className="error-bar">
          <span>⚠️ {error}</span>
          <button onClick={onClearError}>关闭</button>
        </div>
      )}

      <div className="message-list">
        {messages.length === 0 ? (
          <div className="welcome">
            <h2>👋 你好，我是 DeepSeek AI 助手</h2>
            <p>在下方输入消息开始对话，支持多轮流式聊天与会话历史持久化。</p>
          </div>
        ) : (
          messages.map((msg, idx) => (
            <MessageBubble
              key={msg.id}
              message={msg}
              typing={streaming && idx === messages.length - 1 && msg.role === 'assistant'}
            />
          ))
        )}
        <div ref={bottomRef} />
      </div>

      <InputBar disabled={streaming} onSend={onSend} />
    </main>
  )
}