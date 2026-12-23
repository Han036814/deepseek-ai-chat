function hostnameOf(url) {
  try {
    return new URL(url).hostname
  } catch {
    return url
  }
}

/**
 * 联网搜索结果来源列表（跟随对应 AI 消息展示）。
 * 点击可在新标签页打开来源网址。
 */
export default function SourceList({ sources }) {
  if (!sources || sources.length === 0) return null
  return (
    <div className="source-list">
      <div className="source-list-title">🔍 联网搜索来源</div>
      {sources.map((s, i) => (
        <a
          key={`${s.url}-${i}`}
          className="source-item"
          href={s.url}
          target="_blank"
          rel="noopener noreferrer"
          title={s.snippet}
        >
          <span className="source-index">[{i + 1}]</span>
          <span className="source-title">{s.title || hostnameOf(s.url)}</span>
          <span className="source-url">{hostnameOf(s.url)}</span>
        </a>
      ))}
    </div>
  )
}