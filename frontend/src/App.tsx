import { useEffect, useState } from 'react'
import { BrowserRouter, Link, Route, Routes } from 'react-router-dom'
import { api } from './api'
import { AuthContext, Me, useAuth } from './auth-context'
import Auth from './auth'
import ContestList from './pages/ContestList'
import Contest from './pages/Contest'

function Header() {
  const { me, logout } = useAuth()
  if (!me) return null
  return (
    <header>
      <Link to="/">CYBER<span>RANGE</span></Link>
      <span className="muted">
        {me.username} · {me.role}
        <button className="link" onClick={() => logout()}>退出</button>
      </span>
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
            </Routes>
          </main>
          <footer>Cyber Range · 基础练习靶场</footer>
        </div>
      </BrowserRouter>
    </AuthContext.Provider>
  )
}
