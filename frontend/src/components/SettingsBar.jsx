/**
 * 聊天设置栏：模型切换下拉。
 * （深度思考开关、联网搜索开关在后续任务中扩展至此）
 */
export default function SettingsBar({ model, onModelChange }) {
  return (
    <div className="settings-bar">
      <label className="setting-item">
        <span className="setting-label">模型</span>
        <select value={model} onChange={(e) => onModelChange(e.target.value)}>
          <option value="deepseek-chat">DeepSeek-V3（快速）</option>
          <option value="deepseek-reasoner">DeepSeek-R1（深度思考）</option>
        </select>
      </label>
    </div>
  )
}