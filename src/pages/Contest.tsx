import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth-context'
import { contestStatusLabel, formatTime } from '../format'
import ChallengeDetail from './ChallengeDetail'

interface ContestInfo {
  id: number
  title: string
  mode: string
  start_at: number | null
  end_at: number | null
  status: string
  team_size: number
  can_manage?: boolean
}

interface Challenge {
  id: number
  title: string
  category: string | null
  difficulty: string | null
  description: string
  points: number
  kind: string
  published: boolean
  solved: boolean
}

interface Participation { team: { id: number; name: string; invite_code: string | null } | null }
interface BoardRow { rank: number; team_id: number; name: string; score: number; last_score_at: number }
interface Participant { id: number; username: string }

const CATEGORIES = ['Web', 'Pwn', 'Crypto', 'Misc', 'Reverse']
const DIFFICULTIES = ['easy', 'medium', 'hard', 'insane']

const emptyChallenge = () => ({
  title: '', category: 'Web', difficulty: 'easy',
  description: '', points: 100, flag: '', kind: 'attachment',
})

export default function Contest() {
  const { id } = useParams()
  const cid = Number(id)
  const { me } = useAuth()
  const isAdmin = me?.role === 'admin'

  const [contest, setContest] = useState<ContestInfo | null>(null)
  const [challenges, setChallenges] = useState<Challenge[]>([])
  const [participation, setParticipation] = useState<Participation>({ team: null })
  const [board, setBoard] = useState<BoardRow[]>([])
  const [participants, setParticipants] = useState<Participant[]>([])
  const [tab, setTab] = useState<'challenges' | 'team' | 'board' | 'participants'>('challenges')
  const [category, setCategory] = useState('')
  const [difficulty, setDifficulty] = useState('')
  const [current, setCurrent] = useState<Challenge | null>(null)
  const [error, setError] = useState('')
  const [teamName, setTeamName] = useState('')
  const [inviteCode, setInviteCode] = useState('')
  const [chForm, setChForm] = useState(emptyChallenge)
  const [msg, setMsg] = useState('')

  const load = useCallback(async () => {
    try {
      const info = await api<ContestInfo>(`/contests/${cid}`)
      setContest(info)
      if (info.can_manage) {
        try {
          const r = await api<{ data: Participant[] }>(`/contests/${cid}/participants`)
          setParticipants(r.data || [])
        } catch { setParticipants([]) }
      }
    } catch { /* ignore */ }
    try { setChallenges(await api<Challenge[]>(`/contests/${cid}/challenges`)) } catch { setChallenges([]) }
    try { setParticipation(await api<Participation>(`/contests/${cid}/participation`)) } catch { /* ignore */ }
    try { setBoard(await api<BoardRow[]>(`/contests/${cid}/scoreboard`)) } catch { /* ignore */ }
  }, [cid])

  useEffect(() => { load() }, [load])

  async function run(fn: () => Promise<void>) {
    setError('')
    try { await fn() } catch (e) { setError((e as Error).message) }
  }

  async function register() {
    await run(async () => { await api(`/contests/${cid}/register`, 'POST'); await load() })
  }
  async function createTeam() {
    await run(async () => { await api(`/contests/${cid}/teams`, 'POST', { name: teamName }); setTeamName(''); await load() })
  }
  async function joinTeam() {
    await run(async () => { await api(`/contests/${cid}/teams/join`, 'POST', { code: inviteCode }); setInviteCode(''); await load() })
  }
  async function enterPlay() {
    await run(async () => {
      await api(`/contests/${cid}/play`)
      setTab('challenges')
      await load()
    })
  }

  async function publishContest() {
    await run(async () => { await api(`/contests/${cid}/publish`, 'POST'); await load() })
  }
  async function publishChallenge(challengeId: number) {
    await run(async () => { await api(`/contests/${cid}/challenges/${challengeId}/publish`, 'POST'); await load() })
  }
  async function removeChallenge(c: Challenge) {
    if (!window.confirm(`确定删除题目「${c.title}」？相关提交与得分会一并删除。`)) return
    await run(async () => { await api(`/contests/${cid}/challenges/${c.id}`, 'DELETE'); await load() })
  }
  async function createChallenge(e: React.FormEvent) {
    e.preventDefault()
    setMsg('')
    await run(async () => {
      await api(`/contests/${cid}/challenges`, 'POST', {
        title: chForm.title,
        category: chForm.category,
        difficulty: chForm.difficulty,
        description: chForm.description,
        points: Number(chForm.points),
        flag: chForm.flag,
        kind: chForm.kind,
      })
      setChForm({ ...chForm, title: '', description: '', flag: '' })
      setMsg('题目已保存为草稿，点题目卡片上的“发布”对选手可见')
      await load()
    })
  }

  const filtered = challenges.filter(c =>
    (!category || c.category === category) && (!difficulty || c.difficulty === difficulty))

  return (
    <div>
      <Link to="/" className="muted">← 返回比赛中心</Link>
      {contest && (
        <>
          <h1>{contest.title}</h1>
          <p className="muted">
            {formatTime(contest.start_at)} — {formatTime(contest.end_at)} · {contestStatusLabel(contest.status)}
            {contest.can_manage && <span className="tag" style={{ marginLeft: 10 }}>本场管理员</span>}
          </p>
          {isAdmin && contest.status === 'draft' && (
            <button onClick={publishContest}>开赛</button>
          )}
        </>
      )}
      {error && <p className="error">{error}</p>}

      <div className="tabs">
        <button className={tab === 'challenges' ? 'active' : ''} onClick={() => setTab('challenges')}>题目</button>
        <button className={tab === 'team' ? 'active' : ''} onClick={() => { setTab('team'); setCurrent(null) }}>报名与队伍</button>
        <button className={tab === 'board' ? 'active' : ''} onClick={() => { setTab('board'); setCurrent(null) }}>排行榜</button>
        {contest?.can_manage && (
          <button className={tab === 'participants' ? 'active' : ''}
                  onClick={() => { setTab('participants'); setCurrent(null) }}>本场名单</button>
        )}
      </div>

      {tab === 'challenges' && (
        <div>
          {isAdmin && (
            <form className="card" style={{ marginBottom: 20 }} onSubmit={createChallenge}>
              <h2>创建题目（管理员）</h2>
              <label>标题</label>
              <input value={chForm.title} onChange={e => setChForm({ ...chForm, title: e.target.value })} />
              <div style={{ display: 'flex', gap: 12 }}>
                <div style={{ flex: 1 }}>
                  <label>分类</label>
                  <select value={chForm.category} onChange={e => setChForm({ ...chForm, category: e.target.value })}>
                    {CATEGORIES.map(c => <option key={c} value={c}>{c}</option>)}
                  </select>
                </div>
                <div style={{ flex: 1 }}>
                  <label>难度</label>
                  <select value={chForm.difficulty} onChange={e => setChForm({ ...chForm, difficulty: e.target.value })}>
                    {DIFFICULTIES.map(d => <option key={d} value={d}>{d}</option>)}
                  </select>
                </div>
                <div style={{ flex: 1 }}>
                  <label>分值</label>
                  <input type="number" min={1} value={chForm.points}
                         onChange={e => setChForm({ ...chForm, points: Number(e.target.value) })} />
                </div>
              </div>
              <label>说明</label>
              <textarea value={chForm.description} rows={3}
                        onChange={e => setChForm({ ...chForm, description: e.target.value })} />
              <label>Flag（不会明文保存）</label>
              <input type="password" value={chForm.flag}
                     onChange={e => setChForm({ ...chForm, flag: e.target.value })} placeholder="flag{...}" />
              <label>类型</label>
              <select value={chForm.kind} onChange={e => setChForm({ ...chForm, kind: e.target.value })}>
                <option value="attachment">附件题</option>
                <option value="docker">Docker 题</option>
              </select>
              <div style={{ marginTop: 12 }}>
                <button type="submit">保存草稿</button>
              </div>
              {msg && <p className="success">{msg}</p>}
            </form>
          )}

          <div style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
            <select value={category} onChange={e => setCategory(e.target.value)} style={{ width: 'auto' }}>
              <option value="">全部分类</option>
              {CATEGORIES.map(c => <option key={c} value={c}>{c}</option>)}
            </select>
            <select value={difficulty} onChange={e => setDifficulty(e.target.value)} style={{ width: 'auto' }}>
              <option value="">全部难度</option>
              {DIFFICULTIES.map(d => <option key={d} value={d}>{d}</option>)}
            </select>
          </div>
          <div className="grid">
            {filtered.map(c => (
              <div key={c.id} className="card" style={{ cursor: 'pointer' }} onClick={() => setCurrent(c)}>
                <span className="tag">{c.category}</span>
                {c.solved && <span className="tag" style={{ marginLeft: 8 }}>已解决</span>}
                {isAdmin && !c.published && (
                  <button className="ghost" style={{ marginLeft: 8, padding: '2px 8px', fontSize: 12 }}
                          onClick={e => { e.stopPropagation(); publishChallenge(c.id) }}>发布</button>
                )}
                {isAdmin && (
                  <button className="danger" style={{ marginLeft: 8, padding: '2px 8px', fontSize: 12 }}
                          onClick={e => { e.stopPropagation(); removeChallenge(c) }}>删除</button>
                )}
                <h2>{c.title}</h2>
                <p className="muted">{c.points} 分 · {c.difficulty}</p>
                {isAdmin && <p className="muted">{c.published ? '已发布' : '草稿'}</p>}
              </div>
            ))}
          </div>
          {!filtered.length && <p className="muted">暂无题目（报名且比赛开始后可见）</p>}
          {current && (
            <ChallengeDetail contestId={cid} challenge={current}
              onClose={() => { setCurrent(null); load() }} />
          )}
        </div>
      )}

      {tab === 'team' && (
        <div className="card" style={{ maxWidth: 520 }}>
          {contest?.mode === 'individual' ? (
            <div>
              <p>报名状态：{participation.team ? `已报名（${participation.team.name}）` : '尚未报名'}</p>
              {!participation.team && <button onClick={register}>报名</button>}
            </div>
          ) : (
            <div>
              {participation.team ? (
                <div>
                  <p>队伍：{participation.team.name}</p>
                  {participation.team.invite_code && <p className="mono">邀请码：{participation.team.invite_code}</p>}
                </div>
              ) : (
                <div>
                  <label>创建队伍</label>
                  <div style={{ display: 'flex', gap: 8 }}>
                    <input value={teamName} onChange={e => setTeamName(e.target.value)} placeholder="队伍名称" />
                    <button onClick={createTeam}>创建</button>
                  </div>
                </div>
              )}
              <div style={{ marginTop: 16 }}>
                <label>加入队伍</label>
                <div style={{ display: 'flex', gap: 8 }}>
                  <input value={inviteCode} onChange={e => setInviteCode(e.target.value)} placeholder="邀请码" />
                  <button onClick={joinTeam}>加入</button>
                </div>
              </div>
            </div>
          )}
          {participation.team && (
            <div style={{ marginTop: 16 }}>
              <button onClick={enterPlay}>进入参赛区</button>
            </div>
          )}
        </div>
      )}

      {tab === 'board' && (
        <table>
          <thead><tr><th>名次</th><th>队伍</th><th>得分</th></tr></thead>
          <tbody>
            {board.map(r => (
              <tr key={r.team_id} style={participation.team?.id === r.team_id ? { color: 'var(--green)' } : {}}>
                <td>{r.rank}</td><td>{r.name}</td><td>{r.score}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {tab === 'participants' && (
        <div>
          {participants.length === 0 ? (
            <p className="muted">暂无报名选手</p>
          ) : (
            <table>
              <thead><tr><th>编号</th><th>用户名</th></tr></thead>
              <tbody>
                {participants.map(p => (
                  <tr key={p.id}><td>{p.id}</td><td>{p.username}</td></tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  )
}
