import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import SourceList from './SourceList.jsx'
import ThinkingPanel from './ThinkingPanel.jsx'

/**
 * 单条消息气泡。
 * - 用户消息：纯文本渲染；
 * - AI 消息：Markdown 渲染（react-markdown + GFM：表格/任务列表/删除线），
 *   流式期间对不完整 Markdown 增量容错渲染；
 * - R1 深度思考：reasoning 非空时显示可折叠思考面板；
 * - typing=true（AI 正在生成最后一条回复）时显示光标/思考动画。
 */
export default function MessageBubble({ message, typing }) {
  const isUser = message.role === 'user'
  const hasReasoning = typeof message.reasoning === 'string' && message.reasoning.length > 0

  return (
    <div className={`message-bubble ${isUser ? 'user' : 'assistant'}`}>
      <div className="bubble-role">{isUser ? '我' : 'DeepSeek'}</div>
      <div className="bubble-content">
        {hasReasoning && <ThinkingPanel reasoning={message.reasoning} typing={typing} />}
        {isUser ? (
          message.content
        ) : (
          <>
            {message.searchStatus === 'searching' && (
              <div className="search-status">
                🔍 正在联网搜索：{message.searchQuery}…
              </div>
            )}
            {message.searchStatus === 'search_failed' && (
              <div className="search-status warn">
                ⚠️ 联网搜索不可用，本次回复未参考网页信息
              </div>
            )}
            <div className="markdown-body">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {message.content}
              </ReactMarkdown>
            </div>
            {message.sources?.length > 0 && <SourceList sources={message.sources} />}
          </>
        )}
        {typing &&
          !hasReasoning &&
          (message.content ? (
            <span className="typing-cursor">▍</span>
          ) : (
            <span className="thinking">思考中…</span>
          ))}
        {typing && hasReasoning && !message.content && (
          <span className="thinking">思考中…</span>
        )}
      </div>
    </div>
  )
}