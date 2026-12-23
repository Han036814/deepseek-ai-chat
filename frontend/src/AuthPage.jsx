import { useState } from 'react'
import { api, setStoredToken } from './api.js'

/**
 * 登录 / 注册页：双 Tab 切换，前端基础校验，后端返回错误原样展示。
 * 登录/注册成功后保存 token 并回调 onLogin(user)。
 */
export default function AuthPage({ onLogin }) {
  const [mode, setMode] = useState('login') // 'login' | 'register'
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [error, setError] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  const switchMode = (next) => {
    setMode(next)
    setError(null)
    setConfirmPassword('')
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)

    const name = username.trim()
    if (name.length < 3 || name.length > 20) {
      setError('用户名需要 3–20 个字符')
      return
    }
    if (password.length < 6 || password.length > 72) {
      setError('密码需要 6–72 个字符')
      return
    }
    if (mode === 'register' && password !== confirmPassword) {
      setError('两次输入的密码不一致')
      return
    }

    setSubmitting(true)
    try {
      const data =
        mode === 'register'
          ? await api.register(name, password)
          : await api.login(name, password)
      setStoredToken(data.access_token)
      onLogin(data.user)
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-card">
        <h1 className="auth-logo">🤖 DeepSeek 聊天</h1>
        <p className="auth-subtitle">
          {mode === 'login' ? '登录后开始与 AI 对话' : '注册账号，开启智能对话'}
        </p>

        <div className="auth-tabs">
          <button
            type="button"
            className={mode === 'login' ? 'active' : ''}
            onClick={() => switchMode('login')}
          >
            登录
          </button>
          <button
            type="button"
            className={mode === 'register' ? 'active' : ''}
            onClick={() => switchMode('register')}
          >
            注册
          </button>
        </div>

        <form onSubmit={handleSubmit}>
          <input
            type="text"
            placeholder="用户名"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            maxLength={20}
            disabled={submitting}
          />
          <input
            type="password"
            placeholder="密码"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
            maxLength={72}
            disabled={submitting}
          />
          {mode === 'register' && (
            <input
              type="password"
              placeholder="确认密码"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              autoComplete="new-password"
              maxLength={72}
              disabled={submitting}
            />
          )}

          {error && <div className="auth-error">⚠️ {error}</div>}

          <button type="submit" className="auth-submit" disabled={submitting}>
            {submitting ? '提交中…' : mode === 'login' ? '登 录' : '注 册'}
          </button>
        </form>

        <p className="auth-tip">React + FastAPI + MySQL · Docker Compose 部署</p>
      </div>
    </div>
  )
}