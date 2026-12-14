import { useEffect, useState } from 'react'
import { api, uploadFile } from '../api'
import { useAuth } from '../auth-context'
import { submissionLabel } from '../format'

interface Challenge {
  id: number
  title: string
  category: string | null
  difficulty: string | null
  description: string
  points: number
  kind: string
}

interface Attachment { id: number; file_name: string; file_size: number | null }

interface Props { contestId: number; challenge: Challenge; onClose: () => void }

export default function ChallengeDetail({ contestId, challenge, onClose }: Props) {
  const { me } = useAuth()
  const isAdmin = me?.role === 'admin'
  const base = `/contests/${contestId}/challenges/${challenge.id}/attachments`

  const [attachments, setAttachments] = useState<Attachment[]>([])
  const [flag, setFlag] = useState('')
  const [result, setResult] = useState('')
  const [busy, setBusy] = useState(false)
  const [uploadMsg, setUploadMsg] = useState('')

  async function loadAttachments() {
    try { setAttachments(await api<Attachment[]>(base)) } catch { setAttachments([]) }
  }

  useEffect(() => { loadAttachments() }, [contestId, challenge.id])

  async function upload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    if (!file) return
    setUploadMsg('')
    try {
      await uploadFile(base, file)
      await loadAttachments()
      setUploadMsg('附件已上传')
    } catch (err) {
      setUploadMsg((err as Error).message)
    } finally {
      e.target.value = ''
    }
  }

  async function submit() {
    setBusy(true)
    setResult('')
    try {
      const r = await api<{ status: string; points: number }>(
        `/contests/${contestId}/challenges/${challenge.id}/submit`, 'POST', { flag })
      setResult(submissionLabel(r.status))
    } catch (e) {
      setResult((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const isGood = result.includes('正确') || result.includes('已解出')

  return (
    <div className="card" style={{ marginTop: 24 }}>
      <h2>{challenge.title}</h2>
      <p className="muted">{challenge.points} 分 · {challenge.category} · {challenge.difficulty}</p>
      <p style={{ whiteSpace: 'pre-wrap' }}>{challenge.description}</p>

      <div>
        <p className="muted">附件</p>
        {attachments.length > 0 ? (
          <ul>
            {attachments.map(a => (
              <li key={a.id}>
                <a href={`/api${base}/${a.id}`}>{a.file_name}</a>
                <span className="muted">（{a.file_size} bytes）</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="muted">暂无附件</p>
        )}
        {isAdmin && (
          <div style={{ marginTop: 8 }}>
            <label>上传附件（≤ 10 MiB）</label>
            <input type="file" onChange={upload} />
            {uploadMsg && <p className={uploadMsg === '附件已上传' ? 'success' : 'error'}>{uploadMsg}</p>}
          </div>
        )}
      </div>

      <label>Flag</label>
      <div style={{ display: 'flex', gap: 8 }}>
        <input value={flag} onChange={e => setFlag(e.target.value)} placeholder="flag{...}" className="mono" />
        <button onClick={submit} disabled={busy}>提交</button>
      </div>
      {result && <p className={isGood ? 'success' : 'error'}>{result}</p>}
      <button className="ghost" onClick={onClose} style={{ marginTop: 12 }}>关闭</button>
    </div>
  )
}
