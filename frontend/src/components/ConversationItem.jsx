import { useEffect, useRef, useState } from 'react'

/**
 * 侧边栏单个会话项：选中、内联重命名（✏️）、删除（✕）。
 * 重命名：Enter/失焦保存，Esc 取消。
 */
export default function ConversationItem({ conversation, active, onSelect, onDelete, onRename }) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(conversation.title)
  const inputRef = useRef(null)

  useEffect(() => {
    if (editing) inputRef.current?.select()
  }, [editing])

  const startEdit = (e) => {
    e.stopPropagation()
    setDraft(conversation.title)
    setEditing(true)
  }

  const commit = () => {
    setEditing(false)
    const title = draft.trim()
    if (title && title !== conversation.title) {
      onRename(conversation.id, title)
    }
  }

  const cancel = () => {
    setEditing(false)
    setDraft(conversation.title)
  }

  const handleDelete = (e) => {
    e.stopPropagation()
    if (window.confirm(`确定删除会话「${conversation.title}」吗？其消息将一并删除。`)) {
      onDelete()
    }
  }

  const handleEditKeyDown = (e) => {
    e.stopPropagation() // 编辑时不冒泡到会话项的键盘选中
    if (e.key === 'Enter') commit()
    if (e.key === 'Escape') cancel()
  }

  return (
    <div
      className={`conversation-item ${active ? 'active' : ''}`}
      onClick={() => !editing && onSelect()}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => !editing && e.key === 'Enter' && onSelect()}
    >
      <div className="conversation-info">
        {editing ? (
          <input
            ref={inputRef}
            className="rename-input"
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={handleEditKeyDown}
            onBlur={commit}
            maxLength={200}
            onClick={(e) => e.stopPropagation()}
            aria-label="重命名会话"
          />
        ) : (
          <>
            <span className="conversation-title" title={conversation.title}>
              {conversation.title}
            </span>
            <span className="conversation-meta">{conversation.message_count} 条消息</span>
          </>
        )}
      </div>
      {!editing && (
        <>
          <button className="icon-btn" title="重命名" onClick={startEdit}>
            ✏️
          </button>
          <button className="icon-btn delete-btn" title="删除会话" onClick={handleDelete}>
            ✕
          </button>
        </>
      )}
    </div>
  )
}