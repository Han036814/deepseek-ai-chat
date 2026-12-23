import ConversationItem from './ConversationItem.jsx'

export default function Sidebar({
  conversations,
  currentId,
  loading,
  user,
  onSelect,
  onNew,
  onDelete,
  onRename,
  onLogout,
}) {
  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <h1 className="logo">
          <span className="logo-icon">🤖</span> DeepSeek 聊天
        </h1>
        <button className="new-chat-btn" onClick={onNew}>
          ＋ 新会话
        </button>
      </div>

      <nav className="conversation-list">
        {loading ? (
          <p className="empty-hint">加载中…</p>
        ) : conversations.length === 0 ? (
          <p className="empty-hint">还没有会话，点击上方按钮开始聊天</p>
        ) : (
          conversations.map((conv) => (
            <ConversationItem
              key={conv.id}
              conversation={conv}
              active={conv.id === currentId}
              onSelect={() => onSelect(conv.id)}
              onDelete={() => onDelete(conv.id)}
              onRename={(id, title) => onRename(id, title)}
            />
          ))
        )}
      </nav>

      <footer className="sidebar-footer">
        <div className="user-info">
          <span className="user-avatar">{user?.username?.[0]?.toUpperCase() || '?'}</span>
          <span className="user-name" title={user?.username}>
            {user?.username}
          </span>
        </div>
        <button className="logout-btn" onClick={onLogout}>
          退出
        </button>
      </footer>
    </aside>
  )
}