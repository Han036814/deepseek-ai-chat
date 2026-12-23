export default function ConversationItem({ conversation, active, onSelect, onDelete }) {
  const handleDelete = (e) => {
    e.stopPropagation()
    if (window.confirm(`确定删除会话「${conversation.title}」吗？其消息将一并删除。`)) {
      onDelete()
    }
  }

  return (
    <div
      className={`conversation-item ${active ? 'active' : ''}`}
      onClick={onSelect}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => e.key === 'Enter' && onSelect()}
    >
      <div className="conversation-info">
        <span className="conversation-title" title={conversation.title}>
          {conversation.title}
        </span>
        <span className="conversation-meta">{conversation.message_count} 条消息</span>
      </div>
      <button className="delete-btn" title="删除会话" onClick={handleDelete}>
        ✕
      </button>
    </div>
  )
}