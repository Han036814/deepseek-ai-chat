/**
 * 聊天设置栏：模型切换 + 深度思考开关 + 联网搜索开关。
 * 深度思考开关与模型选择双向联动：开=R1（deepseek-reasoner），关=V3（deepseek-chat）。
 */
export default function SettingsBar({ model, onModelChange, webSearch, onWebSearchChange }) {
  const deepThinking = model === 'deepseek-reasoner'

  return (
    <div className="settings-bar">
      <label className="setting-item">
        <span className="setting-label">模型</span>
        <select value={model} onChange={(e) => onModelChange(e.target.value)}>
          <option value="deepseek-chat">DeepSeek-V3（快速）</option>
          <option value="deepseek-reasoner">DeepSeek-R1（深度思考）</option>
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