import { useState } from 'react'

export default function InputBar({ disabled, onSend }) {
  const [text, setText] = useState('')

  const submit = () => {
    const value = text.trim()
    if (!value || disabled) return
    onSend(value)
    setText('')
  }

  const handleKeyDown = (e) => {
    // Enter 发送，Shift+Enter 换行，中文输入法组合输入期间不发送
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault()
      submit()
    }
  }

  return (
    <div className="input-bar">
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder={disabled ? 'AI 正在生成回复…' : '输入消息，Enter 发送，Shift+Enter 换行'}
        rows={1}
        disabled={disabled}
      />
      <button onClick={submit} disabled={disabled || !text.trim()}>
        {disabled ? '生成中…' : '发送'}
      </button>
    </div>
  )
}