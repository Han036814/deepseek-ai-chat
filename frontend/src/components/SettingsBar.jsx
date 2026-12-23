/**
 * 聊天设置栏：模型切换 + 深度思考开关 + 联网搜索开关。
 * 模型下拉选项由后端 /api/models 动态提供（展示服务商实际模型名），失败时回退静态选项。
 * 深度思考开关与模型选择双向联动：开=reasoner，关=chat。
 */

const FALLBACK_MODELS = [
  { id: 'deepseek-chat', label: '快速模式' },
  { id: 'deepseek-reasoner', label: '深度思考模式' },
]

export default function SettingsBar({ models, model, onModelChange, webSearch, onWebSearchChange }) {
  const options = models && models.length > 0 ? models : FALLBACK_MODELS
  const deepThinking = model === 'deepseek-reasoner'

  return (
    <div className="settings-bar">
      <label className="setting-item">
        <span className="setting-label">模型</span>
        <select value={model} onChange={(e) => onModelChange(e.target.value)}>
          {options.map((m) => (
            <option key={m.id} value={m.id}>
              {m.label}
            </option>
          ))}
        </select>
      </label>

      <div className="setting-item">
        <span className="setting-label">深度思考</span>
        <button
          type="button"
          role="switch"
          aria-checked={deepThinking}
          aria-label="深度思考开关"
          className={`toggle-switch ${deepThinking ? 'on' : ''}`}
          onClick={() => onModelChange(deepThinking ? 'deepseek-chat' : 'deepseek-reasoner')}
        >
          <span className="toggle-knob" />
        </button>
        {deepThinking && <span className="setting-hint">展示思考过程</span>}
      </div>

      <div className="setting-item">
        <span className="setting-label">🌐 联网搜索</span>
        <button
          type="button"
          role="switch"
          aria-checked={webSearch}
          aria-label="联网搜索开关"
          className={`toggle-switch ${webSearch ? 'on' : ''}`}
          onClick={() => onWebSearchChange(!webSearch)}
        >
          <span className="toggle-knob" />
        </button>
        {webSearch && <span className="setting-hint">回答将参考网页结果</span>}
      </div>
    </div>
  )
}