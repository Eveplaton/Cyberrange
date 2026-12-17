import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  Alert, App as AntdApp, Button, Card, Space, Table, Tabs, Tag, Typography,
} from 'antd'
import type { TableProps } from 'antd'
import { api } from '../api'
import { useAuth } from '../auth-context'
import { contestStatusLabel, formatTime } from '../format'

interface ContestInfo {
  id: number
  title: string
  start_at: number | null
  end_at: number | null
  status: string
  can_manage?: boolean
}

interface Participant { id: number; username: string }

export default function Contest() {  // 赛事详情页：报名、进入参赛区、本场名单
  const { id } = useParams()
  const cid = Number(id)
  const { me } = useAuth()
  const { message } = AntdApp.useApp()

  const [contest, setContest] = useState<ContestInfo | null>(null)
  const [registered, setRegistered] = useState(false)
  const [participants, setParticipants] = useState<Participant[]>([])
  const [inPlay, setInPlay] = useState(false)
  const [tab, setTab] = useState('registration')

  const load = useCallback(async () => {  // 加载比赛详情、我的报名状态与本场名单（有权限时）
    try {
      const info = await api<ContestInfo>(`/contests/${cid}`)
      setContest(info)
      if (info.can_manage) {
        try {
          const r = await api<{ data: Participant[] }>(`/contests/${cid}/participants`)
          setParticipants(r.data || [])
        } catch { setParticipants([]) }
      }
    } catch (e) {
      message.error((e as Error).message)
    }
    try {
      const p = await api<{ registered: boolean }>(`/contests/${cid}/participation`)
      setRegistered(p.registered)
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

  async function enterPlay() {  // 进入参赛区（必须已报名）
    try {
      await api(`/contests/${cid}/play`)
      setInPlay(true)
      message.success('已进入参赛区')
    } catch (e) {
      message.error((e as Error).message)
    }
  }

  const participantColumns: TableProps<Participant>['columns'] = [
    { title: '编号', dataIndex: 'id', key: 'id', width: 100 },
    { title: '用户名', dataIndex: 'username', key: 'username' },
  ]

  const registrationTab = (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16, maxWidth: 640 }}>
      <Card>
        <Space direction="vertical" size={12}>
          <Typography.Text>
            报名状态：{registered ? <Tag color="green">已报名</Tag> : <Tag>尚未报名</Tag>}
          </Typography.Text>

          {contest?.can_manage && !registered && (
            <Typography.Text type="secondary">
              当前账号是本场管理员，可以查看本场名单，不能报名本场。
            </Typography.Text>
          )}

          {!registered && !contest?.can_manage && (
            <div>
              <Button type="primary" onClick={register}>报名参赛</Button>
            </div>
          )}

          {registered && (
            <div>
              <Button type="primary" onClick={enterPlay}>进入参赛区</Button>
            </div>
          )}
        </Space>
      </Card>

      {inPlay && (
        <Alert
          type="success"
          showIcon
          message="已进入参赛区"
          description={`${me?.username ?? ''}，你已进入「${contest?.title ?? ''}」的参赛区。`}
        />
      )}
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
            children: (
              <Table<Participant>
                rowKey="id"
                dataSource={participants}
                pagination={false}
                columns={participantColumns}
                locale={{ emptyText: '暂无报名选手' }}
              />
            ),
          }] : []),
        ]}
      />
    </div>
  )
}
