import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  App as AntdApp, Button, Card, Space, Tabs, Tag, Typography,
} from 'antd'
import { api } from '../api'
import { contestStatusLabel, formatTime } from '../format'
import ParticipantManager from '../components/ParticipantManager'

interface ContestInfo {
  id: number
  title: string
  start_at: number | null
  end_at: number | null
  status: string
  can_manage?: boolean
}

export default function Contest() {  // 赛事详情页：报名、进入参赛区、本场名单管理
  const { id } = useParams()
  const cid = Number(id)
  const navigate = useNavigate()
  const { message } = AntdApp.useApp()

  const [contest, setContest] = useState<ContestInfo | null>(null)
  const [registered, setRegistered] = useState(false)
  const [participantStatus, setParticipantStatus] = useState<string | null>(null)
  const [tab, setTab] = useState('registration')

  const load = useCallback(async () => {  // 加载比赛详情与我的报名状态
    try {
      const info = await api<ContestInfo>(`/contests/${cid}`)
      setContest(info)
    } catch (e) {
      message.error((e as Error).message)
    }
    try {
      const p = await api<{ registered: boolean; status?: string | null }>(`/contests/${cid}/participation`)
      setRegistered(p.registered)
      setParticipantStatus(p.status ?? null)
    } catch { /* ignore */ }
  }, [cid])

  useEffect(() => { load() }, [load])

  async function register() {  // 报名参赛
    try {
      await api(`/contests/${cid}/register`, 'POST')
      message.success('报名成功')
      await load()
    } catch (e) {
      message.error((e as Error).message)
    }
  }

  async function enterPlay() {  // 校验已报名资格后进入参赛区页面
    try {
      await api(`/contests/${cid}/play`)
      navigate(`/contest/${cid}/play`)
    } catch (e) {
      message.error((e as Error).message)
    }
  }

  const registrationTab = (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16, maxWidth: 640 }}>
      <Card>
        <Space direction="vertical" size={12}>
          <Typography.Text>
            报名状态：{registered ? <Tag color="green">已报名</Tag> : <Tag>尚未报名</Tag>}
            {registered && participantStatus === 'banned' && (
              <Tag color="red" style={{ marginLeft: 6 }}>参赛资格已停用</Tag>
            )}
          </Typography.Text>

          {contest?.can_manage && !registered && (
            <Typography.Text type="secondary">
              当前账号是本场管理员，可以在「本场名单」中管理名单，不能报名本场。
            </Typography.Text>
          )}

          {registered && participantStatus === 'banned' && (
            <Typography.Text type="danger">
              你已被本场管理员停用参赛资格，暂时无法进入参赛区，请联系本场管理员处理。
            </Typography.Text>
          )}

          {!registered && !contest?.can_manage && (
            <div>
              <Button type="primary" onClick={register}>报名参赛</Button>
            </div>
          )}

          {registered && participantStatus === 'active' && (
            <div>
              <Button type="primary" onClick={enterPlay}>进入参赛区</Button>
            </div>
          )}
        </Space>
      </Card>
    </div>
  )

  return (
    <div>
      <Link to="/" style={{ color: 'var(--green)' }}>← 返回赛事列表</Link>
      {contest && (
        <div style={{ marginTop: 12 }}>
          <Typography.Title level={2} style={{ margin: '8px 0' }}>{contest.title}</Typography.Title>
          <Space wrap>
            <Typography.Text type="secondary">
              {formatTime(contest.start_at)} — {formatTime(contest.end_at)} · {contestStatusLabel(contest.status)}
            </Typography.Text>
            {contest.can_manage && <Tag color="geekblue">本场管理员</Tag>}
          </Space>
        </div>
      )}

      <Tabs
        activeKey={tab}
        onChange={setTab}
        style={{ marginTop: 12 }}
        items={[
          { key: 'registration', label: '报名与参赛区', children: registrationTab },
          ...(contest?.can_manage ? [{
            key: 'participants',
            label: '本场名单',
            children: <ParticipantManager contestId={cid} />,
          }] : []),
        ]}
      />
    </div>
  )
}
