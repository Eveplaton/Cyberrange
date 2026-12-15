import { useEffect, useState } from 'react'
import { BrowserRouter, Link, Route, Routes } from 'react-router-dom'
import { api } from './api'
import { AuthContext, Me, useAuth } from './auth-context'
import Auth from './auth'
import Admin from './pages/Admin'
import ContestList from './pages/ContestList'
import Contest from './pages/Contest'

const navStyle = {
  color: 'var(--text)', fontSize: 15, fontWeight: 600,
  fontFamily: 'inherit', textDecoration: 'none',
}

function Header() {
  const { me, logout } = useAuth()
  if (!me) return null
  const perms = me.permissions || []
  const showAdmin = me.role === 'admin' || perms.includes('user:manage') || perms.includes('role:manage') || perms.includes('contest:manage')
  return (
    <header>
      <Link to="/">CYBER<span>RANGE</span></Link>
      <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
        <Link to="/" style={navStyle}>赛事</Link>
        {showAdmin && <Link to="/admin" style={navStyle}>后台</Link>}
        <span className="muted">
          {me.username} · {me.role}
          <button className="link" onClick={() => logout()}>退出</button>
        </span>
      </div>
    </header>
  )
}

export default function App() {
  const [me, setMe] = useState<Me | null>(null)
  const [loading, setLoading] = useState(true)

  async function refresh() {
    try {
      setMe(await api<Me>('/auth/me'))
    } catch {
      setMe(null)
    } finally {
      setLoading(false)
    }
  }
  async function logout() {
    try { await api('/auth/logout', 'POST') } catch { /* ignore */ }
    setMe(null)
  }

  useEffect(() => { refresh() }, [])

  if (loading) {
    return <div className="shell"><main>加载中…</main></div>
  }

  return (
    <AuthContext.Provider value={{ me, loading, setMe, logout }}>
      <BrowserRouter>
        <div className="shell">
          <Header />
          <main>
            <Routes>
              <Route path="/" element={me ? <ContestList /> : <Auth />} />
              <Route path="/contest/:id" element={me ? <Contest /> : <Auth />} />
              <Route path="/admin" element={me ? <Admin /> : <Auth />} />
            </Routes>
          </main>
          <footer>Cyber Range · 基础练习靶场</footer>
        </div>
      </BrowserRouter>
    </AuthContext.Provider>
  )
}
