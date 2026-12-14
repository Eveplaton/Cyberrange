import { useState } from 'react'
import { api } from './api'
import { Me, useAuth } from './auth-context'

export default function Auth() {
  const { setMe } = useAuth()
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError('')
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
          {error && <p className="error">{error}</p>}
          <div style={{ marginTop: 16, display: 'flex', gap: 10 }}>
            <button type="submit" disabled={busy}>{mode === 'login' ? '登录' : '注册'}</button>
            <button type="button" className="ghost" onClick={() => setMode(mode === 'login' ? 'register' : 'login')}>
              {mode === 'login' ? '创建账号' : '返回登录'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
