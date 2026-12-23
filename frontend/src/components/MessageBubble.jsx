import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

/**
 * 单条消息气泡。
 * - 用户消息：纯文本渲染；
 * - AI 消息：Markdown 渲染（react-markdown + GFM：表格/任务列表/删除线），
 *   流式期间对不完整 Markdown 增量容错渲染；
 * - typing=true（AI 正在生成最后一条回复）时显示光标/思考动画。
 */
export default function MessageBubble({ message, typing }) {
  const isUser = message.role === 'user'
  return (
    <div className={`message-bubble ${isUser ? 'user' : 'assistant'}`}>
      <div className="bubble-role">{isUser ? '我' : 'DeepSeek'}</div>
      <div className="bubble-content">
        {isUser ? (
          message.content
        ) : (
          <div className="markdown-body">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {message.content}
            </ReactMarkdown>
          </div>
        )}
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