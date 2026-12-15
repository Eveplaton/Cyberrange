import { useEffect, useState } from 'react'
import { Alert, App as AntdApp, Button, Card, List, Typography, Upload } from 'antd'
import { UploadOutlined } from '@ant-design/icons'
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
  const { message } = AntdApp.useApp()
  const isAdmin = me?.role === 'admin'
  const base = `/contests/${contestId}/challenges/${challenge.id}/attachments`

  const [attachments, setAttachments] = useState<Attachment[]>([])
  const [flag, setFlag] = useState('')
  const [result, setResult] = useState<{ ok: boolean; text: string } | null>(null)
  const [busy, setBusy] = useState(false)
  const [uploading, setUploading] = useState(false)

  async function loadAttachments() {
    try { setAttachments(await api<Attachment[]>(base)) } catch { setAttachments([]) }
  }

  useEffect(() => { loadAttachments() }, [contestId, challenge.id])

  async function doUpload(file: File) {
    setUploading(true)
    try {
      await uploadFile(base, file)
      await loadAttachments()
      message.success('附件已上传')
    } catch (e) {
      message.error((e as Error).message)
    } finally {
      setUploading(false)
    }
  }

  async function submit() {
    if (!flag.trim()) { message.warning('请输入 Flag'); return }
    setBusy(true)
    setResult(null)
    try {
      const r = await api<{ status: string; points: number }>(
        `/contests/${contestId}/challenges/${challenge.id}/submit`, 'POST', { flag })
      setResult({ ok: r.status === 'correct' || r.status === 'already_solved', text: submissionLabel(r.status) })
    } catch (e) {
      setResult({ ok: false, text: (e as Error).message })
    } finally {
      setBusy(false)
    }
  }

  return (
    <Card style={{ marginTop: 24 }}>
      <Typography.Title level={3} style={{ marginTop: 0 }}>{challenge.title}</Typography.Title>
      <Typography.Text type="secondary">
        {challenge.points} 分 · {challenge.category} · {challenge.difficulty}
      </Typography.Text>
      <Typography.Paragraph style={{ whiteSpace: 'pre-wrap', marginTop: 12 }}>
        {challenge.description}
      </Typography.Paragraph>

      <Typography.Text type="secondary">附件</Typography.Text>
      {attachments.length > 0 ? (
        <List
          size="small"
          dataSource={attachments}
          renderItem={a => (
            <List.Item>
              <a href={`/api${base}/${a.id}`}>{a.file_name}</a>
              <Typography.Text type="secondary">（{a.file_size} bytes）</Typography.Text>
            </List.Item>
          )}
        />
      ) : (
        <Typography.Paragraph type="secondary" style={{ marginTop: 4 }}>暂无附件</Typography.Paragraph>
      )}

      {isAdmin && (
        <div style={{ marginTop: 8 }}>
          <Upload showUploadList={false} beforeUpload={file => { doUpload(file as File); return false }}>
            <Button icon={<UploadOutlined />} loading={uploading}>上传附件（≤ 10 MiB）</Button>
          </Upload>
        </div>
      )}

      <div style={{ marginTop: 16 }}>
        <Typography.Text>Flag</Typography.Text>
        <div style={{ display: 'flex', gap: 8, marginTop: 6, maxWidth: 520 }}>
          <input
            className="ant-input mono"
            value={flag}
            onChange={e => setFlag(e.target.value)}
            placeholder="flag{...}"
            onKeyDown={e => { if (e.key === 'Enter') submit() }}
          />
          <Button type="primary" onClick={submit} loading={busy}>提交</Button>
        </div>
        {result && (
          <Alert style={{ marginTop: 12 }} type={result.ok ? 'success' : 'error'} title={result.text} showIcon />
        )}
      </div>

      <div style={{ marginTop: 16 }}>
        <Button onClick={onClose}>关闭</Button>
      </div>
    </Card>
  )
}
