import { useEffect, useState } from 'react'
import { App as AntdApp, Alert, Card, Tabs, Tag, Typography } from 'antd'
import { api } from '../api'
import { contestStatusLabel, formatTime } from '../format'
import ParticipantManager from '../components/ParticipantManager'

interface Contest {
  id: number
  title: string
  start_at: number | null
  end_at: number | null
  status: string
  can_manage?: boolean
}

export default function ContestManage() {  // 赛事管理界面：查看有管理权限的赛事并管理其人员名单
  const { message } = AntdApp.useApp()
  const [contests, setContests] = useState<Contest[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    ;(async () => {
      try {
        const list = await api<Contest[]>('/contests')
        setContests(list.filter(c => c.can_manage))
      } catch (e) {
        message.error((e as Error).message)
      } finally {
        setLoading(false)
      }
    })()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <div>
      <Typography.Text style={{ color: 'var(--green-dim)', letterSpacing: 3, fontSize: 12, fontWeight: 700 }}>
        CONTEST MANAGEMENT
      </Typography.Text>
      <Typography.Title level={2} style={{ margin: '8px 0' }}>赛事管理</Typography.Title>
      <Typography.Paragraph type="secondary">
        管理本场赛事的人员名单：可以把用户加入本场名单，也可以将选手移出本场名单。
      </Typography.Paragraph>

      {!loading && contests.length === 0 && (
        <Alert type="info" showIcon message="当前账号没有可管理的赛事。" />
      )}

      {contests.length > 0 && (
        <Tabs
          items={contests.map(c => ({
            key: String(c.id),
            label: c.title,
            children: (
              <div>
                <Card style={{ marginBottom: 16 }}>
                  <Typography.Text type="secondary">
                    {formatTime(c.start_at)} — {formatTime(c.end_at)} · {contestStatusLabel(c.status)}
                  </Typography.Text>{' '}
                  <Tag color="geekblue">本场管理员</Tag>
                </Card>
                <ParticipantManager contestId={c.id} />
              </div>
            ),
          }))}
        />
      )}
    </div>
  )
}
