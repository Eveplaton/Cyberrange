import { useEffect, useState } from 'react'
import { api } from '../api'
import { useAuth } from '../auth-context'

interface RoleBrief { id: number; code: string; name: string }
interface UserItem { id: number; username: string; status: string; roles: RoleBrief[]; role_ids: number[] }
interface PermItem { id: number; code: string; name: string; competition_id: number | null; scope: string }
interface RoleItem { id: number; code: string; name: string; permissions: PermItem[]; permission_ids: number[] }

export default function Admin() {
  const { me } = useAuth()
  const perms = me?.permissions || []
  const canUserManage = perms.includes('user:manage')
  const canRoleManage = perms.includes('role:manage')

  const [tab, setTab] = useState<'users' | 'roles'>('users')
  const [users, setUsers] = useState<UserItem[]>([])
  const [roles, setRoles] = useState<RoleItem[]>([])
  const [permissions, setPermissions] = useState<PermItem[]>([])
  const [q, setQ] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const [newUser, setNewUser] = useState({ username: '', password: '' })
  const [newRole, setNewRole] = useState<{ name: string; permIds: number[] }>({ name: '', permIds: [] })
  const [assignUser, setAssignUser] = useState<UserItem | null>(null)
  const [assignIds, setAssignIds] = useState<number[]>([])
  const [resetUser, setResetUser] = useState<UserItem | null>(null)
  const [resetPwd, setResetPwd] = useState('')

  async function run(fn: () => Promise<void>) {
    setError('')
    setNotice('')
    try { await fn() } catch (e) { setError((e as Error).message) }
  }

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
      try { await loadRoles() } catch (e) { setError((e as Error).message) }
      try { await loadPermissions() } catch (e) { setError((e as Error).message) }
      if (canUserManage) {
        try { await loadUsers('') } catch (e) { setError((e as Error).message) }
      }
    })()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  async function createUser(e: React.FormEvent) {
    e.preventDefault()
    await run(async () => {
      const r = await api('/users', 'POST', newUser)
      if (r.code === 1001) {
        setError(r.message || '用户名已存在')
        return
      }
      setNotice(r.message || '创建成功')
      setNewUser({ username: '', password: '' })
      await loadUsers()
    })
  }

  async function toggleStatus(u: UserItem) {
    await run(async () => {
      const status = u.status === 'active' ? 'ban' : 'active'
      const r = await api(`/users/${u.id}/status`, 'PATCH', { status })
      setNotice(r.message || '操作成功')
      await loadUsers()
    })
  }

  function openReset(u: UserItem) {
    setResetUser(u)
    setResetPwd('')
  }

  async function saveReset() {
    if (!resetUser) return
    await run(async () => {
      const r = await api(`/users/${resetUser.id}/reset-password`, 'POST', { password: resetPwd })
      setNotice(r.message || '密码已重置')
      setResetUser(null)
      setResetPwd('')
    })
  }

  async function openAssign(u: UserItem) {
    setAssignUser(u)
    setAssignIds(u.role_ids || [])
  }

  async function removeUser(u: UserItem) {
    if (!window.confirm(`确定删除用户「${u.username}」？其角色、报名与提交记录会一并清除，且不可恢复。`)) return
    await run(async () => {
      const r = await api(`/users/${u.id}`, 'DELETE')
      setNotice(r.message || '用户已删除')
      await loadUsers()
    })
  }

  async function saveAssign() {
    if (!assignUser) return
    await run(async () => {
      await api(`/users/${assignUser.id}/roles`, 'PUT', { role_ids: assignIds })
      setNotice('角色已保存')
      setAssignUser(null)
      await loadUsers()
    })
  }

  async function createRole(e: React.FormEvent) {
    e.preventDefault()
    await run(async () => {
      const r = await api('/roles', 'POST', { name: newRole.name, permission_ids: newRole.permIds })
      setNotice(r.message || '角色已创建')
      setNewRole({ name: '', permIds: [] })
      await loadRoles()
    })
  }

  return (
    <div>
      <p className="eyebrow">ADMIN</p>
      <h1>后台管理</h1>
      {error && <p className="error">{error}</p>}
      {notice && <p className="success">{notice}</p>}

      <div className="tabs">
        <button className={tab === 'users' ? 'active' : ''}
                onClick={() => { setTab('users'); run(async () => { if (canUserManage) await loadUsers() }) }}>用户管理</button>
        <button className={tab === 'roles' ? 'active' : ''}
                onClick={() => { setTab('roles'); run(async () => { await loadRoles(); await loadPermissions() }) }}>角色管理</button>
      </div>

      {tab === 'users' && (
        <div>
          {!canUserManage && <p className="muted">当前账号没有「管理用户」权限。</p>}
          {canUserManage && (
            <>
              <form className="card" style={{ marginBottom: 20 }} onSubmit={createUser}>
                <h2>新建用户</h2>
                <div style={{ display: 'flex', gap: 12, alignItems: 'flex-end' }}>
                  <div style={{ flex: 1 }}>
                    <label>用户名</label>
                    <input value={newUser.username}
                           onChange={e => setNewUser({ ...newUser, username: e.target.value })} />
                  </div>
                  <div style={{ flex: 1 }}>
                    <label>初始密码（至少 8 位）</label>
                    <input value={newUser.password}
                           onChange={e => setNewUser({ ...newUser, password: e.target.value })} />
                  </div>
                  <button type="submit">创建用户</button>
                </div>
              </form>

              <div style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
                <input value={q} onChange={e => setQ(e.target.value)} placeholder="按用户名搜索" style={{ maxWidth: 280 }} />
                <button onClick={() => run(async () => { await loadUsers(q) })}>搜索</button>
              </div>

              <table>
                <thead><tr><th>编号</th><th>用户名</th><th>状态</th><th>角色</th><th>操作</th></tr></thead>
                <tbody>
                  {users.map(u => (
                    <tr key={u.id}>
                      <td>{u.id}</td>
                      <td>{u.username}</td>
                      <td>{u.status === 'active' ? '已启用' : '已停用'}</td>
                      <td>{u.roles.map(r => r.name).join('、') || '—'}</td>
                      <td>
                        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                          <button className="ghost" style={{ padding: '2px 8px', fontSize: 12 }}
                                  onClick={() => toggleStatus(u)}>{u.status === 'active' ? '停用' : '启用'}</button>
                          <button className="ghost" style={{ padding: '2px 8px', fontSize: 12 }}
                                  onClick={() => openReset(u)}>重置密码</button>
                          {canRoleManage && (
                            <button className="ghost" style={{ padding: '2px 8px', fontSize: 12 }}
                                    onClick={() => openAssign(u)}>分配角色</button>
                          )}
                          {me?.id !== u.id && u.username !== 'admin' && (
                            <button className="danger" style={{ padding: '2px 8px', fontSize: 12 }}
                                    onClick={() => removeUser(u)}>删除</button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}

          {assignUser && canRoleManage && (
            <div className="card" style={{ marginTop: 20, maxWidth: 560 }}>
              <h2>分配角色 · {assignUser.username}</h2>
              {roles.length === 0 && <p className="muted">暂无角色</p>}
              {roles.map(r => (
                <label key={r.id} style={{ display: 'flex', alignItems: 'center', gap: 8, color: 'var(--text)', fontSize: 14, margin: '6px 0' }}>
                  <input type="checkbox" style={{ width: 'auto' }} checked={assignIds.includes(r.id)}
                         onChange={e => setAssignIds(e.target.checked ? [...assignIds, r.id] : assignIds.filter(x => x !== r.id))} />
                  {r.name}
                </label>
              ))}
              <div style={{ marginTop: 12, display: 'flex', gap: 8 }}>
                <button onClick={saveAssign}>保存</button>
                <button className="ghost" onClick={() => setAssignUser(null)}>取消</button>
              </div>
            </div>
          )}

          {resetUser && canUserManage && (
            <div className="card" style={{ marginTop: 20, maxWidth: 560 }}>
              <h2>重置密码 · {resetUser.username}</h2>
              <label>新密码（至少 8 位）</label>
              <input value={resetPwd} onChange={e => setResetPwd(e.target.value)} placeholder="至少 8 位" />
              <div style={{ marginTop: 12, display: 'flex', gap: 8 }}>
                <button onClick={saveReset}>确定</button>
                <button className="ghost" onClick={() => setResetUser(null)}>取消</button>
              </div>
            </div>
          )}
        </div>
      )}

      {tab === 'roles' && (
        <div>
          {!canRoleManage && <p className="muted">当前账号没有「管理角色」权限，仅可查看。</p>}
          {canRoleManage && (
            <form className="card" style={{ marginBottom: 20 }} onSubmit={createRole}>
              <h2>新建角色</h2>
              <label>角色名称</label>
              <input value={newRole.name} onChange={e => setNewRole({ ...newRole, name: e.target.value })}
                     placeholder="例如：账号管理员 / 新生赛裁判" />
              <label>勾选权限（全平台权限 + 某场比赛的管理权限）</label>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                {permissions.map(p => (
                  <label key={p.id} style={{ display: 'flex', alignItems: 'center', gap: 8, color: 'var(--text)', fontSize: 14, margin: '4px 0' }}>
                    <input type="checkbox" style={{ width: 'auto' }} checked={newRole.permIds.includes(p.id)}
                           onChange={e => setNewRole({
                             ...newRole,
                             permIds: e.target.checked ? [...newRole.permIds, p.id] : newRole.permIds.filter(x => x !== p.id),
                           })} />
                    {p.name} <span className="muted mono" style={{ fontSize: 12 }}>{p.code}</span>
                  </label>
                ))}
              </div>
              <div style={{ marginTop: 12 }}>
                <button type="submit">创建角色</button>
              </div>
            </form>
          )}

          <table>
            <thead><tr><th>编号</th><th>角色</th><th>权限</th></tr></thead>
            <tbody>
              {roles.map(r => (
                <tr key={r.id}>
                  <td>{r.id}</td>
                  <td>{r.name} <span className="muted mono" style={{ fontSize: 12 }}>{r.code}</span></td>
                  <td>{r.permissions.map(p => p.name).join('、') || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
