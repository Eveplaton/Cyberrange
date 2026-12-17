import { useEffect, useState } from 'react'
import { BrowserRouter, Link, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import {
  App as AntdApp, Button, ConfigProvider, Dropdown, Layout, Menu, Space, Spin, theme as antdTheme,
} from 'antd'
import type { MenuProps } from 'antd'
import {
  ControlOutlined, LogoutOutlined, TeamOutlined, TrophyOutlined, UserOutlined,
} from '@ant-design/icons'
import { api } from './api'
import { AuthContext, Me, useAuth } from './auth-context'
import Auth from './auth'
import Home from './pages/Home'
import Admin from './pages/Admin'
import ContestList from './pages/ContestList'
import ContestManage from './pages/ContestManage'
import Contest from './pages/Contest'
import Play from './pages/Play'

function roleLabel(role?: string) {  // 角色代码 → 中文显示名
  return role === 'admin' ? '管理员' : '选手'
}

function Header() {  // 顶部导航：赛事/后台入口、账号下拉退出
  const { me, logout } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()

  const perms = me?.permissions || []
  const showAdmin = !!me && (
    me.role === 'admin' || perms.includes('user:manage') || perms.includes('role:manage') || perms.includes('contest:manage')
  )
  const showContestManage = !!me && (
    me.role === 'admin' || perms.includes('contest:manage') || perms.some(p => p.startsWith('competition:manage:'))
  )
  const selectedKey = location.pathname.startsWith('/admin')
    ? '/admin'
    : location.pathname.startsWith('/manage') ? '/manage' : '/'

  const menuItems: MenuProps['items'] = me
    ? [
        { key: '/', icon: <TrophyOutlined />, label: '赛事' },
        ...(showContestManage ? [{ key: '/manage', icon: <TeamOutlined />, label: '赛事管理' }] : []),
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
      </Space>
    </Layout.Header>
  )
}

export default function App() {  // 应用根组件：启动拉 /auth/me 判登录态，配置路由与主题
  const [me, setMe] = useState<Me | null>(null)
  const [loading, setLoading] = useState(true)

  async function refresh() {  // 启动时获取当前用户；401 视为未登录
    try {
      setMe(await api<Me>('/auth/me'))
    } catch {
      setMe(null)
    } finally {
      setLoading(false)
    }
  }
  async function logout() {  // 退出登录：通知后端清 Cookie 并清空登录态
    try { await api('/auth/logout', 'POST') } catch { /* ignore */ }
    setMe(null)
  }

  useEffect(() => { refresh() }, [])

  const themeConfig = {
    algorithm: antdTheme.darkAlgorithm,
    token: {
      colorPrimary: '#00e88f',
      borderRadius: 8,
      fontFamily: "'Inter', 'Microsoft YaHei', system-ui, sans-serif",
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
                  <Header />
                  <main style={{ minHeight: '70vh', padding: '32px 0' }}>
                    <Routes>
                      <Route path="/" element={me ? <ContestList /> : <Home />} />
                      <Route path="/login" element={me ? <Navigate to="/" replace /> : <Auth />} />
                      <Route path="/manage" element={me ? <ContestManage /> : <Navigate to="/login" replace />} />
                      <Route path="/contest/:id" element={me ? <Contest /> : <Navigate to="/login" replace />} />
                      <Route path="/contest/:id/play" element={me ? <Play /> : <Navigate to="/login" replace />} />
                      <Route path="/admin" element={me ? <Admin /> : <Navigate to="/login" replace />} />
                      <Route path="*" element={<Navigate to="/" replace />} />
                    </Routes>
                  </main>
                  <div style={{ textAlign: 'center', color: 'var(--muted)', fontSize: 12, padding: '24px 0', borderTop: '1px solid var(--border)' }}>
                    网络靶场 · 基础运维开发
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
