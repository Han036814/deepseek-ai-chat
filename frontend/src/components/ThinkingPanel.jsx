import { useState } from 'react'

/**
 * 深度思考面板（DeepSeek-R1 reasoning_content）。
 * - 流式生成中自动展开，实时滚动显示思考过程；
 * - 生成结束自动折叠，可手动展开回看；
 * - 标题显示思考字数。
 */
export default function ThinkingPanel({ reasoning, typing }) {
  const [manualOpen, setManualOpen] = useState(null)
  // 未手动干预时：流式中自动展开，结束后折叠
  const open = manualOpen !== null ? manualOpen : typing

  return (
    <div className={`thinking-panel ${open ? 'open' : ''}`}>
      <button
        type="button"
        className="thinking-header"
        onClick={() => setManualOpen(!open)}
      >
        <span className="thinking-icon">🧠</span>
        <span>{typing ? '深度思考中…' : '已深度思考'}</span>
        <span className="thinking-chars">{reasoning.length} 字</span>
        <span className="thinking-arrow">{open ? '▾' : '▸'}</span>
      </button>
      {open && <div className="thinking-content">{reasoning}</div>}
    </div>
  )
}