import { useState } from 'react'
import { App as AntdApp, Button, Card, Form, Input, Space, Typography } from 'antd'
import { api } from './api'
import { Me, useAuth } from './auth-context'

const USERNAME_RE = /^[a-zA-Z0-9_-]{3,64}$/
type Mode = 'login' | 'register'

export default function Auth() {  // 登录/注册页：同一表单切换 mode，登录后拉 me 进入系统
  const { setMe } = useAuth()
  const { message } = AntdApp.useApp()
  const [mode, setMode] = useState<Mode>('login')
  const [busy, setBusy] = useState(false)
  const [hint, setHint] = useState(false)

  async function onFinish(values: { username: string; password: string }) {  // 提交表单：注册提示后切回登录；登录成功再拉 /auth/me
    setBusy(true)
    try {
      await api(`/auth/${mode}`, 'POST', values)
      if (mode === 'register') {
        message.success('注册成功，请登录')
        toggle('login')
        return
      }
      const me = await api<Me>('/auth/me')
      setMe(me)
    } catch (err) {
      message.error((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  function toggle(next: Mode) {  // 在登录/注册模式间切换并收起提示
    setMode(next)
    setHint(false)
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center', paddingTop: 40 }}>
      <div style={{ width: '100%', maxWidth: 420 }}>
        <Typography.Text style={{ letterSpacing: 3, fontSize: 12, fontWeight: 700, color: 'var(--green-dim)' }}>
          CYBER RANGE
        </Typography.Text>
        <Typography.Title level={2} style={{ margin: '10px 0 4px' }}>网络靶场</Typography.Title>
        <Typography.Text type="secondary">登录后查看赛事、报名参赛；管理员可进入后台管理账号与角色。</Typography.Text>
        <Card style={{ textAlign: 'left', marginTop: 20 }}>
          <Form key={mode} layout="vertical" onFinish={onFinish} requiredMark={false}>
            <Form.Item
              name="username"
              label="账号"
              rules={[
                { required: true, message: '请输入账号' },
                ...(mode === 'register'
                  ? [{ pattern: USERNAME_RE, message: '账号需为 3–64 位，只能包含字母、数字、下划线 _ 或短横线 -' }]
                  : []),
              ]}
            >
              <Input autoComplete="username" />
            </Form.Item>
            <Form.Item
              name="password"
              label="密码"
              rules={[
                { required: true, message: '请输入密码' },
                ...(mode === 'register' ? [{ min: 8, message: '密码至少 8 位' }] : []),
              ]}
            >
              <Input.Password autoComplete="current-password" />
            </Form.Item>
            {mode === 'register' && (
              <Typography.Paragraph type="secondary" style={{ fontSize: 12, marginTop: -8 }}>
                账号：3–64 位字母、数字、_ 或 -；密码：至少 8 位
              </Typography.Paragraph>
            )}
            <Button type="primary" htmlType="submit" block loading={busy}>
              {mode === 'login' ? '登录' : '注册'}
            </Button>
          </Form>
          <Space style={{ marginTop: 8 }}>
            <Button type="link" style={{ paddingLeft: 0 }} onClick={() => toggle(mode === 'login' ? 'register' : 'login')}>
              {mode === 'login' ? '创建账号' : '返回登录'}
            </Button>
            {mode === 'login' && (
              <Button type="link" onClick={() => setHint(!hint)}>忘记密码？</Button>
            )}
          </Space>
          {mode === 'login' && hint && (
            <Typography.Paragraph type="secondary" style={{ fontSize: 12, marginBottom: 0 }}>
              忘记密码请联系管理员，由管理员在后台「用户管理」中重置密码。
            </Typography.Paragraph>
          )}
        </Card>
      </div>
    </div>
  )
}
