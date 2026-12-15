import { useState } from 'react'
import { api } from './api'
import { Me, useAuth } from './auth-context'

const USERNAME_RE = /^[a-zA-Z0-9_-]{3,64}$/
type Mode = 'login' | 'register'

export default function Auth() {
  const { setMe } = useAuth()
  const [mode, setMode] = useState<Mode>('login')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [hint, setHint] = useState(false)
  const [busy, setBusy] = useState(false)

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setError('')
    if (mode === 'register') {
      if (!USERNAME_RE.test(username)) {
        setError('账号需为 3–64 位，只能包含字母、数字、下划线 _ 或短横线 -')
        return
      }
      if (password.length < 8) {
        setError('密码至少 8 位')
        return
      }
    } else if (!username || !password) {
      setError('请输入账号和密码')
      return
    }
    setBusy(true)
    try {
      await api(`/auth/${mode}`, 'POST', { username, password })
      const me = await api<Me>('/auth/me')
      setMe(me)
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  function toggle(next: Mode) {
    setMode(next)
    setError('')
    setHint(false)
  }

  return (
    <div style={{
      minHeight: '70vh', display: 'flex', flexDirection: 'column',
      justifyContent: 'center', alignItems: 'center', textAlign: 'center',
    }}>
      <div style={{ width: '100%', maxWidth: 420 }}>
        <p className="eyebrow">CAPTURE THE FLAG</p>
        <h1>探索 · 解题 · 突破</h1>
        <p className="muted">进入比赛，开始你的挑战。</p>
        <form className="card" onSubmit={submit} style={{ textAlign: 'left', marginTop: 16 }}>
          <label>账号</label>
          <input value={username} onChange={e => setUsername(e.target.value)} autoComplete="username" />
          <label>密码</label>
          <input type="password" value={password} onChange={e => setPassword(e.target.value)} autoComplete="current-password" />
          {mode === 'register' && (
            <p className="muted" style={{ fontSize: 12, margin: '8px 0 0' }}>
              账号：3–64 位字母、数字、_ 或 -；密码：至少 8 位
            </p>
          )}
          {error && <p className="error">{error}</p>}
          <div style={{ marginTop: 16, display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
            <button type="submit" disabled={busy}>{mode === 'login' ? '登录' : '注册'}</button>
            <button type="button" className="ghost" onClick={() => toggle(mode === 'login' ? 'register' : 'login')}>
              {mode === 'login' ? '创建账号' : '返回登录'}
            </button>
            {mode === 'login' && (
              <button type="button" className="link" onClick={() => setHint(!hint)}>忘记密码？</button>
            )}
          </div>
          {mode === 'login' && hint && (
            <p className="muted" style={{ fontSize: 12, margin: '8px 0 0' }}>
              忘记密码请联系管理员，由管理员在后台「用户管理」中重置密码。
            </p>
          )}
        </form>
      </div>
    </div>
  )
}
