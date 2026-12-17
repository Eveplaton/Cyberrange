import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { Alert, Button, Card, Descriptions, Space, Spin, Tag, Typography } from 'antd'
import { api } from '../api'
import { contestStatusLabel, formatTime } from '../format'

interface ContestInfo {
  id: number
  title: string
  start_at: number | null
  end_at: number | null
  status: string
}

interface PlayData {
  contest_id: number
  contest_title: string
  user_id: number
  username: string
  number: number
  team_id: number
  team_name: string
  status: string
}

export default function Play() {  // 参赛区页面：校验已报名资格后展示选手的本场参赛信息
  const { id } = useParams()
  const cid = Number(id)
  const navigate = useNavigate()
  const [play, setPlay] = useState<PlayData | null>(null)
  const [contest, setContest] = useState<ContestInfo | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    ;(async () => {
      try {
        const r = await api<{ code: number; message: string; data: PlayData }>(`/contests/${cid}/play`)
        setPlay(r.data)
        try {
          setContest(await api<ContestInfo>(`/contests/${cid}`))
        } catch { /* ignore */ }
      } catch (e) {
        setError((e as Error).message)
      } finally {
        setLoading(false)
      }
    })()
  }, [cid])

  if (loading) {
    return <div style={{ display: 'flex', justifyContent: 'center', paddingTop: 80 }}><Spin /></div>
  }

  if (error) {
    return (
      <div style={{ maxWidth: 640 }}>
        <Link to={`/contest/${cid}`} style={{ color: 'var(--green)' }}>← 返回赛事详情</Link>
        <div style={{ marginTop: 16 }}>
          <Alert type="error" showIcon title="无法进入参赛区" description={error} />
          <Space style={{ marginTop: 16 }} wrap>
            <Button onClick={() => navigate(`/contest/${cid}`)}>返回赛事详情</Button>
            <Button onClick={() => navigate('/')}>返回赛事列表</Button>
          </Space>
        </div>
      </div>
    )
  }

  return (
    <div style={{ maxWidth: 720 }}>
      <Link to={`/contest/${cid}`} style={{ color: 'var(--green)' }}>← 返回赛事详情</Link>
      <div style={{ marginTop: 12 }}>
        <Typography.Text style={{ color: 'var(--green-dim)', letterSpacing: 3, fontSize: 12, fontWeight: 700 }}>
          PLAY ZONE
        </Typography.Text>
        <Typography.Title level={2} style={{ margin: '8px 0' }}>参赛区 · {play?.contest_title}</Typography.Title>
        {contest && (
          <Typography.Text type="secondary">
            {formatTime(contest.start_at)} — {formatTime(contest.end_at)} · {contestStatusLabel(contest.status)}
          </Typography.Text>
        )}
      </div>

      <Card title="我的参赛信息" style={{ marginTop: 20 }}>
        <Descriptions
          column={1}
          items={[
            { key: 'player', label: '选手', children: play?.username },
            { key: 'number', label: '本场编号', children: play?.number },
            { key: 'status', label: '参赛状态', children: <Tag color="green">已进入参赛区</Tag> },
          ]}
        />
      </Card>

      <Alert
        style={{ marginTop: 20 }}
        type="success"
        showIcon
        title="已进入参赛区"
        description={`${play?.username ?? ''}，你已成功进入「${play?.contest_title ?? ''}」的参赛区。`}
      />

      <Space style={{ marginTop: 20 }} wrap>
        <Button onClick={() => navigate(`/contest/${cid}`)}>返回赛事详情</Button>
        <Button onClick={() => navigate('/')}>返回赛事列表</Button>
      </Space>
    </div>
  )
}
