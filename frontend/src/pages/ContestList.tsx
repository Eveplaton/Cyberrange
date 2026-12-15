import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth-context'
import { contestStatusLabel, formatTime } from '../format'

interface Contest {
  id: number
  title: string
  mode: string
  start_at: number | null
  end_at: number | null
  status: string
  can_manage?: boolean
}

function toLocalInput(seconds: number) {
  const d = new Date(seconds * 1000)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function emptyForm() {
  const now = Math.floor(Date.now() / 1000)
  return {
    title: '',
    mode: 'individual',
    start: toLocalInput(now + 3600),
    end: toLocalInput(now + 7200),
    team_size: 4,
  }
}

export default function ContestList() {
  const { me } = useAuth()
  const isAdmin = me?.role === 'admin'
  const [contests, setContests] = useState<Contest[]>([])
  const [error, setError] = useState('')
  const [form, setForm] = useState(emptyForm)
  const [msg, setMsg] = useState('')

  async function load() {
    try {
      setContests(await api<Contest[]>('/contests'))
    } catch (e) {
      setError((e as Error).message)
    }
  }

  useEffect(() => { load() }, [])

  async function createContest(e: React.FormEvent) {
    e.preventDefault()
    setMsg('')
    try {
      await api('/contests', 'POST', {
        title: form.title,
        mode: form.mode,
        start_at: Math.floor(new Date(form.start).getTime() / 1000),
        end_at: Math.floor(new Date(form.end).getTime() / 1000),
        team_size: Number(form.team_size),
      })
      setForm(emptyForm())
      setMsg('比赛已创建；进入该比赛点“开赛”后才能看题提交')
      await load()
    } catch (e) {
      setMsg((e as Error).message)
    }
  }

  async function removeContest(c: Contest) {
    if (!window.confirm(`确定删除比赛「${c.title}」？其报名、题目、成绩都会一并删除，且不可恢复。`)) return
    setMsg('')
    try {
      await api(`/contests/${c.id}`, 'DELETE')
      await load()
    } catch (e) {
      setMsg((e as Error).message)
    }
  }

  return (
    <div>
      <p className="eyebrow">COMPETITIONS</p>
      <h1>比赛中心</h1>
      <p className="muted">查看赛事安排，组队迎接下一场挑战。</p>
      {error && <p className="error">{error}</p>}

      {isAdmin && (
        <form className="card" style={{ marginTop: 24 }} onSubmit={createContest}>
          <h2>创建比赛（管理员）</h2>
          <label>标题</label>
          <input value={form.title} onChange={e => setForm({ ...form, title: e.target.value })}
                 placeholder="例如：新生赛" />
          <label>赛制</label>
          <select value={form.mode} onChange={e => setForm({ ...form, mode: e.target.value })}>
            <option value="individual">个人赛</option>
            <option value="team">团队赛</option>
          </select>
          <div style={{ display: 'flex', gap: 12 }}>
            <div style={{ flex: 1 }}>
              <label>开始时间</label>
              <input type="datetime-local" value={form.start}
                     onChange={e => setForm({ ...form, start: e.target.value })} />
            </div>
            <div style={{ flex: 1 }}>
              <label>结束时间</label>
              <input type="datetime-local" value={form.end}
                     onChange={e => setForm({ ...form, end: e.target.value })} />
            </div>
          </div>
          <label>队伍人数上限</label>
          <input type="number" min={1} max={20} value={form.team_size}
                 onChange={e => setForm({ ...form, team_size: Number(e.target.value) })} />
          <div style={{ marginTop: 12 }}>
            <button type="submit">创建比赛</button>
          </div>
          {msg && <p className={msg.startsWith('比赛已创建') ? 'success' : 'error'}>{msg}</p>}
        </form>
      )}

      <div className="grid" style={{ marginTop: 24 }}>
        {contests.map(c => (
          <div key={c.id} className="card">
            <Link to={`/contest/${c.id}`} style={{ textDecoration: 'none', color: 'inherit', display: 'block' }}>
              <span className="tag">{c.mode === 'team' ? '团队赛' : '个人赛'}</span>
              {c.can_manage && <span className="tag" style={{ marginLeft: 6 }}>本场管理员</span>}
              <h2>{c.title}</h2>
              <p className="muted">开始 {formatTime(c.start_at)}</p>
              <p className="muted">结束 {formatTime(c.end_at)}</p>
              <p className="muted">{contestStatusLabel(c.status)}</p>
            </Link>
            {isAdmin && (
              <button className="danger" style={{ marginTop: 10 }} onClick={() => removeContest(c)}>删除比赛</button>
            )}
          </div>
        ))}
      </div>
      {!contests.length && <p className="muted">暂无比赛</p>}
    </div>
  )
}
