export default function MessageBubble({ message, typing }) {
  const isUser = message.role === 'user'
  return (
    <div className={`message-bubble ${isUser ? 'user' : 'assistant'}`}>
      <div className="bubble-role">{isUser ? '我' : 'DeepSeek'}</div>
      <div className="bubble-content">
        {message.content}
        {typing &&
          (message.content ? (
            <span className="typing-cursor">▍</span>
          ) : (
            <span className="thinking">思考中…</span>
          ))}
      </div>
    </div>
  )
}