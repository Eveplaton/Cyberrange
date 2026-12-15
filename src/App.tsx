import { useEffect, useState } from 'react'
import { BrowserRouter, Link, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import {
  App as AntdApp, Button, ConfigProvider, Dropdown, Layout, Menu, Space, Spin, theme as antdTheme,
} from 'antd'
import type { MenuProps } from 'antd'
import {
  ControlOutlined, LogoutOutlined, MoonOutlined, SunOutlined, TrophyOutlined, UserOutlined,
} from '@ant-design/icons'
import { api } from './api'
import { AuthContext, Me, useAuth } from './auth-context'
import Auth from './auth'
import Admin from './pages/Admin'
import ContestList from './pages/ContestList'
import Contest from './pages/Contest'

type Theme = 'dark' | 'light'

function roleLabel(role?: string) {
  if (role === 'admin') return '管理员'
  if (role === 'operator') return '运维'
  return '选手'
}

function Header({ theme, onToggleTheme }: { theme: Theme; onToggleTheme: () => void }) {
  const { me, logout } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()

  const perms = me?.permissions || []
  const showAdmin = !!me && (
    me.role === 'admin' || perms.includes('user:manage') || perms.includes('role:manage') || perms.includes('contest:manage')
  )
  const selectedKey = location.pathname.startsWith('/admin') ? '/admin' : '/'

  const menuItems: MenuProps['items'] = me
    ? [
        { key: '/', icon: <TrophyOutlined />, label: '赛事' },
        ...(showAdmin ? [{ key: '/admin', icon: <ControlOutlined />, label: '后台' }] : []),
      ]
    : []

  const accountItems: MenuProps['items'] = [
    { key: 'who', icon: <UserOutlined />, label: `${me?.username ?? ''}（${roleLabel(me?.role)}）`, disabled: true },
    { type: 'divider' },
    { key: 'logout', icon: <LogoutOutlined />, label: '退出登录', danger: true },
  ]

  return (
    <Layout.Header
      style={{
        display: 'flex', alignItems: 'center', gap: 24, height: 72, paddingInline: 0,
        background: 'transparent', borderBottom: '1px solid var(--border)',
      }}
    >
      <Link className="logo" to="/">CYBER<span>RANGE</span></Link>
      {me ? (
        <Menu
          mode="horizontal"
          items={menuItems}
          selectedKeys={[selectedKey]}
          onClick={({ key }) => navigate(key)}
          style={{ flex: 1, minWidth: 0, background: 'transparent', borderBottom: 'none' }}
        />
      ) : (
        <div style={{ flex: 1 }} />
      )}
      <Space>
        {me && (
          <Dropdown
            menu={{ items: accountItems, onClick: ({ key }) => { if (key === 'logout') logout() } }}
            trigger={['click']}
          >
            <Button type="text" icon={<UserOutlined />}>{me.username}</Button>
          </Dropdown>
        )}
        <Button
          onClick={onToggleTheme}
          icon={theme === 'light' ? <SunOutlined /> : <MoonOutlined />}
          aria-label="切换主题"
          title="切换主题"
        />
      </Space>
    </Layout.Header>
  )
}

export default function App() {
  const [me, setMe] = useState<Me | null>(null)
  const [loading, setLoading] = useState(true)
  const [theme, setTheme] = useState<Theme>(() => {
    try {
      return localStorage.getItem('cyber_theme') === 'light' ? 'light' : 'dark'
    } catch {
      return 'dark'
    }
  })

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme)
    try {
      localStorage.setItem('cyber_theme', theme)
    } catch {
      /* ignore */
    }
  }, [theme])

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

  const themeConfig = {
    algorithm: theme === 'dark' ? antdTheme.darkAlgorithm : antdTheme.defaultAlgorithm,
    token: {
      colorPrimary: theme === 'dark' ? '#00e88f' : '#0b7a4b',
      borderRadius: 8,
      fontFamily: "'Inter', 'Microsoft YaHei', system-ui, sans-serif",
      ...(theme === 'dark'
        ? {
            colorBgBase: '#050805',
            colorBgLayout: '#050805',
            colorBgContainer: '#0d1a12',
            colorBgElevated: '#101f16',
            colorBorder: '#123b2a',
            colorBorderSecondary: '#123b2a',
            colorText: '#d1f7e5',
            colorTextSecondary: '#9bc4ac',
            colorTextTertiary: '#5c7a68',
            colorLink: '#00e88f',
          }
        : {
            colorBgLayout: '#f3f7f4',
          }),
    },
  }

  return (
    <ConfigProvider theme={themeConfig}>
      <AntdApp>
        <AuthContext.Provider value={{ me, loading, setMe, logout }}>
          <BrowserRouter>
            {loading ? (
              <div style={{ display: 'flex', justifyContent: 'center', paddingTop: 120 }}><Spin /></div>
            ) : (
              <Layout style={{ minHeight: '100vh', background: 'transparent' }}>
                <div style={{ maxWidth: 1180, margin: '0 auto', width: '100%', padding: '0 24px' }}>
                  <Header theme={theme} onToggleTheme={() => setTheme(theme === 'dark' ? 'light' : 'dark')} />
                  <main style={{ minHeight: '70vh', padding: '32px 0' }}>
                    <Routes>
                      <Route path="/" element={me ? <ContestList /> : <Auth />} />
                      <Route path="/contest/:id" element={me ? <Contest /> : <Auth />} />
                      <Route path="/admin" element={me ? <Admin /> : <Auth />} />
                    </Routes>
                  </main>
                  <div style={{ textAlign: 'center', color: 'var(--muted)', fontSize: 12, padding: '24px 0', borderTop: '1px solid var(--border)' }}>
                    Cyber Range · 基础练习靶场
                  </div>
                </div>
              </Layout>
            )}
          </BrowserRouter>
        </AuthContext.Provider>
      </AntdApp>
    </ConfigProvider>
  )
}
