import { useEffect, useState } from 'react'
import {
  Alert, App as AntdApp, Button, Card, Checkbox, Form, Input, Modal, Popconfirm, Space, Table, Tabs,
  Tag, Typography,
} from 'antd'
import type { TableProps } from 'antd'
import { api } from '../api'
import { useAuth } from '../auth-context'

interface RoleBrief { id: number; code: string; name: string }
interface UserItem { id: number; username: string; status: string; roles: RoleBrief[]; role_ids: number[] }
interface PermItem { id: number; code: string; name: string; competition_id: number | null; scope: string }
interface RoleItem { id: number; code: string; name: string; permissions: PermItem[]; permission_ids: number[] }

export default function Admin() {
  const { me } = useAuth()
  const { message } = AntdApp.useApp()
  const perms = me?.permissions || []
  const canUserManage = perms.includes('user:manage')
  const canRoleManage = perms.includes('role:manage')

  const [tab, setTab] = useState('users')
  const [users, setUsers] = useState<UserItem[]>([])
  const [roles, setRoles] = useState<RoleItem[]>([])
  const [permissions, setPermissions] = useState<PermItem[]>([])
  const [q, setQ] = useState('')

  const [newUserForm] = Form.useForm<{ username: string; password: string }>()
  const [newRoleForm] = Form.useForm<{ name: string; permission_ids: number[] }>()

  const [assignUser, setAssignUser] = useState<UserItem | null>(null)
  const [assignIds, setAssignIds] = useState<number[]>([])
  const [resetUser, setResetUser] = useState<UserItem | null>(null)
  const [resetPwd, setResetPwd] = useState('')
  const [resetBusy, setResetBusy] = useState(false)

  async function loadUsers(search = q) {
    const r = await api(`/users?q=${encodeURIComponent(search)}`)
    setUsers(r.data || [])
  }
  async function loadRoles() {
    const r = await api('/roles')
    setRoles(r.data || [])
  }
  async function loadPermissions() {
    const r = await api('/permissions')
    setPermissions(r.data || [])
  }

  useEffect(() => {
    ;(async () => {
      try { await loadRoles() } catch (e) { message.error((e as Error).message) }
      try { await loadPermissions() } catch (e) { message.error((e as Error).message) }
      if (canUserManage) {
        try { await loadUsers('') } catch (e) { message.error((e as Error).message) }
      }
    })()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  async function createUser(values: { username: string; password: string }) {
    try {
      const r = await api('/users', 'POST', values)
      if (r.code === 1001) {
        message.error(r.message || '用户名已存在')
        return
      }
      message.success(r.message || '创建成功')
      newUserForm.resetFields()
      await loadUsers()
    } catch (e) {
      message.error((e as Error).message)
    }
  }

  async function toggleStatus(u: UserItem) {
    try {
      const status = u.status === 'active' ? 'ban' : 'active'
      const r = await api(`/users/${u.id}/status`, 'PATCH', { status })
      message.success(r.message || '操作成功')
      await loadUsers()
    } catch (e) {
      message.error((e as Error).message)
    }
  }

  async function saveReset() {
    if (!resetUser) return
    setResetBusy(true)
    try {
      const r = await api(`/users/${resetUser.id}/reset-password`, 'POST', { password: resetPwd })
      message.success(r.message || '密码已重置')
      setResetUser(null)
      setResetPwd('')
    } catch (e) {
      message.error((e as Error).message)
    } finally {
      setResetBusy(false)
    }
  }

  async function saveAssign() {
    if (!assignUser) return
    try {
      await api(`/users/${assignUser.id}/roles`, 'PUT', { role_ids: assignIds })
      message.success('角色已保存')
      setAssignUser(null)
      await loadUsers()
    } catch (e) {
      message.error((e as Error).message)
    }
  }

  async function removeUser(u: UserItem) {
    try {
      const r = await api(`/users/${u.id}`, 'DELETE')
      message.success(r.message || '用户已删除')
      await loadUsers()
    } catch (e) {
      message.error((e as Error).message)
    }
  }

  async function createRole(values: { name: string; permission_ids: number[] }) {
    try {
      const r = await api('/roles', 'POST', { name: values.name, permission_ids: values.permission_ids || [] })
      message.success(r.message || '角色已创建')
      newRoleForm.resetFields()
      await loadRoles()
    } catch (e) {
      message.error((e as Error).message)
    }
  }

  const userColumns: TableProps<UserItem>['columns'] = [
    { title: '编号', dataIndex: 'id', key: 'id', width: 70 },
    { title: '用户名', dataIndex: 'username', key: 'username' },
    {
      title: '状态', dataIndex: 'status', key: 'status', width: 90,
      render: (s: string) => <Tag color={s === 'active' ? 'green' : 'red'}>{s === 'active' ? '已启用' : '已停用'}</Tag>,
    },
    {
      title: '角色', key: 'roles',
      render: (_: unknown, u: UserItem) => (
        u.roles.length ? u.roles.map(r => <Tag key={r.id}>{r.name}</Tag>) : <span>—</span>
      ),
    },
    {
      title: '操作', key: 'actions',
      render: (_: unknown, u: UserItem) => (
        <Space wrap size={4}>
          <Button size="small" onClick={() => toggleStatus(u)}>{u.status === 'active' ? '停用' : '启用'}</Button>
          <Button size="small" onClick={() => { setResetUser(u); setResetPwd('') }}>重置密码</Button>
          {canRoleManage && (
            <Button size="small" onClick={() => { setAssignUser(u); setAssignIds(u.role_ids || []) }}>分配角色</Button>
          )}
          {me?.id !== u.id && u.username !== 'admin' && (
            <Popconfirm
              title={`确定删除用户「${u.username}」？`}
              description="其角色、报名与提交记录会一并清除，且不可恢复。"
              okText="删除" cancelText="取消" okButtonProps={{ danger: true }}
              onConfirm={() => removeUser(u)}
            >
              <Button size="small" danger>删除</Button>
            </Popconfirm>
          )}
        </Space>
      ),
    },
  ]

  const roleColumns: TableProps<RoleItem>['columns'] = [
    { title: '编号', dataIndex: 'id', key: 'id', width: 70 },
    {
      title: '角色', key: 'name',
      render: (_: unknown, r: RoleItem) => (
        <span>{r.name} <Typography.Text type="secondary" code style={{ fontSize: 12 }}>{r.code}</Typography.Text></span>
      ),
    },
    {
      title: '权限', key: 'permissions',
      render: (_: unknown, r: RoleItem) => r.permissions.map(p => p.name).join('、') || '—',
    },
  ]

  const usersTab = (
    <div>
      {!canUserManage && (
        <Alert type="info" showIcon title="当前账号没有「管理用户」权限。" style={{ marginBottom: 16 }} />
      )}
      {canUserManage && (
        <>
          <Card title="新建用户" style={{ marginBottom: 16 }}>
            <Form form={newUserForm} layout="inline" onFinish={createUser}>
              <Form.Item
                name="username" label="用户名"
                rules={[
                  { required: true, message: '请输入用户名' },
                  { pattern: /^[a-zA-Z0-9_-]{3,64}$/, message: '3–64 位字母、数字、_ 或 -' },
                ]}
              >
                <Input placeholder="例如：lin" style={{ width: 200 }} />
              </Form.Item>
              <Form.Item
                name="password" label="初始密码"
                rules={[{ required: true, message: '请输入初始密码' }, { min: 8, message: '至少 8 位' }]}
              >
                <Input placeholder="至少 8 位" style={{ width: 200 }} />
              </Form.Item>
              <Button type="primary" htmlType="submit">创建用户</Button>
            </Form>
          </Card>

          <Space style={{ marginBottom: 12 }} wrap>
            <Input.Search
              placeholder="按用户名搜索" style={{ width: 280 }} value={q} allowClear
              onChange={e => setQ(e.target.value)}
              enterButton
              onSearch={value => { setQ(value); loadUsers(value).catch(e => message.error((e as Error).message)) }}
            />
          </Space>

          <Table<UserItem> rowKey="id" dataSource={users} columns={userColumns} pagination={false} />
        </>
      )}
    </div>
  )

  const rolesTab = (
    <div>
      {!canRoleManage && (
        <Alert type="info" showIcon title="当前账号没有「管理角色」权限，仅可查看。" style={{ marginBottom: 16 }} />
      )}
      {canRoleManage && (
        <Card title="新建角色" style={{ marginBottom: 16 }}>
          <Form form={newRoleForm} layout="vertical" onFinish={createRole} initialValues={{ permission_ids: [] }}>
            <Form.Item name="name" label="角色名称" rules={[{ required: true, message: '请输入角色名称' }]}>
              <Input placeholder="例如：账号管理员 / 新生赛裁判" style={{ maxWidth: 420 }} />
            </Form.Item>
            <Form.Item name="permission_ids" label="勾选权限（全平台权限 + 某场比赛的管理权限）">
              <Checkbox.Group
                style={{ display: 'flex', flexDirection: 'column', gap: 6 }}
                options={permissions.map(p => ({ value: p.id, label: `${p.name}（${p.code}）` }))}
              />
            </Form.Item>
            <Button type="primary" htmlType="submit">创建角色</Button>
          </Form>
        </Card>
      )}
      <Table<RoleItem> rowKey="id" dataSource={roles} columns={roleColumns} pagination={false} />
    </div>
  )

  return (
    <div>
      <Typography.Text style={{ color: 'var(--green-dim)', letterSpacing: 3, fontSize: 12, fontWeight: 700 }}>
        ADMIN
      </Typography.Text>
      <Typography.Title level={2} style={{ margin: '8px 0 16px' }}>后台管理</Typography.Title>

      <Tabs
        activeKey={tab}
        onChange={key => {
          setTab(key)
          if (key === 'users') {
            if (canUserManage) loadUsers().catch(e => message.error((e as Error).message))
          } else {
            loadRoles().catch(e => message.error((e as Error).message))
            loadPermissions().catch(e => message.error((e as Error).message))
          }
        }}
        items={[
          { key: 'users', label: '用户管理', children: usersTab },
          { key: 'roles', label: '角色管理', children: rolesTab },
        ]}
      />

      <Modal
        open={!!resetUser}
        title={`重置密码 · ${resetUser?.username ?? ''}`}
        onOk={saveReset} confirmLoading={resetBusy} onCancel={() => setResetUser(null)}
        okText="确定" cancelText="取消"
      >
        <div style={{ marginTop: 12 }}>
          <Typography.Text>新密码（至少 8 位）</Typography.Text>
          <Input.Password
            style={{ marginTop: 6 }} value={resetPwd}
            onChange={e => setResetPwd(e.target.value)} placeholder="至少 8 位"
          />
        </div>
      </Modal>

      <Modal
        open={!!assignUser}
        title={`分配角色 · ${assignUser?.username ?? ''}`}
        onOk={saveAssign} onCancel={() => setAssignUser(null)}
        okText="保存" cancelText="取消"
      >
        {roles.length === 0 && <Typography.Text type="secondary">暂无角色</Typography.Text>}
        <Checkbox.Group
          style={{ display: 'flex', flexDirection: 'column', gap: 8, marginTop: 12 }}
          value={assignIds}
          onChange={v => setAssignIds(v as number[])}
          options={roles.map(r => ({ label: r.name, value: r.id }))}
        />
      </Modal>
    </div>
  )
}
