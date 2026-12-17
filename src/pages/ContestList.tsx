import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  App as AntdApp, Card, Col, Empty, Row, Tag, Typography,
} from 'antd'
import { api } from '../api'
import { contestStatusLabel, formatTime } from '../format'

interface Contest {
  id: number
  title: string
  start_at: number | null
  end_at: number | null
  status: string
  can_manage?: boolean
}

export default function ContestList() {  // 赛事列表：查看赛事安排并报名参赛
  const { message } = AntdApp.useApp()
  const [contests, setContests] = useState<Contest[]>([])

  async function load() {  // 拉取赛事列表
    try {
      setContests(await api<Contest[]>('/contests'))
    } catch (e) {
      message.error((e as Error).message)
    }
  }

  useEffect(() => { load() }, [])

  return (
    <div>
      <Typography.Text style={{ color: 'var(--green-dim)', letterSpacing: 3, fontSize: 12, fontWeight: 700 }}>
        COMPETITIONS
      </Typography.Text>
      <Typography.Title level={2} style={{ margin: '8px 0' }}>赛事</Typography.Title>
      <Typography.Paragraph type="secondary">查看赛事安排，进入赛事详情报名参赛。</Typography.Paragraph>

      <Row gutter={[16, 16]} style={{ marginTop: 24 }}>
        {contests.map(c => (
          <Col key={c.id} xs={24} sm={12} lg={8}>
            <Card hoverable title={<Link to={`/contest/${c.id}`} style={{ color: 'inherit' }}>{c.title}</Link>}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                <div>
                  <Tag>{contestStatusLabel(c.status)}</Tag>
                  {c.can_manage && <Tag color="geekblue">本场管理员</Tag>}
                </div>
                <Typography.Text type="secondary">开始 {formatTime(c.start_at)}</Typography.Text>
                <Typography.Text type="secondary">结束 {formatTime(c.end_at)}</Typography.Text>
              </div>
            </Card>
          </Col>
        ))}
      </Row>
      {!contests.length && <Empty description="暂无赛事" style={{ marginTop: 40 }} />}
    </div>
  )
}
