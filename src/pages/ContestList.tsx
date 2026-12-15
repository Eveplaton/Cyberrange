import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  App as AntdApp, Button, Card, Col, DatePicker, Empty, Form, Input, InputNumber, Popconfirm,
  Row, Select, Typography,
} from 'antd'
import type { Dayjs } from 'dayjs'
import dayjs from 'dayjs'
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

interface CreateForm {
  title: string
  mode: string
  start: Dayjs
  end: Dayjs
  team_size: number
}

export default function ContestList() {
  const { me } = useAuth()
  const { message } = AntdApp.useApp()
  const isAdmin = me?.role === 'admin'
  const [contests, setContests] = useState<Contest[]>([])
  const [form] = Form.useForm<CreateForm>()

  async function load() {
    try {
      setContests(await api<Contest[]>('/contests'))
    } catch (e) {
      message.error((e as Error).message)
    }
  }

  useEffect(() => { load() }, [])

  async function createContest(values: CreateForm) {
    try {
      await api('/contests', 'POST', {
        title: values.title,
        mode: values.mode,
        start_at: Math.floor(values.start.valueOf() / 1000),
        end_at: Math.floor(values.end.valueOf() / 1000),
        team_size: Number(values.team_size),
      })
      form.resetFields()
      form.setFieldsValue({ start: dayjs().add(1, 'hour'), end: dayjs().add(2, 'hour'), team_size: 4 })
      message.success('比赛已创建；进入该比赛点“开赛”后才能看题提交')
      await load()
    } catch (e) {
      message.error((e as Error).message)
    }
  }

  async function removeContest(c: Contest) {
    try {
      await api(`/contests/${c.id}`, 'DELETE')
      message.success('比赛已删除')
      await load()
    } catch (e) {
      message.error((e as Error).message)
    }
  }

  return (
    <div>
      <Typography.Text style={{ color: 'var(--green-dim)', letterSpacing: 3, fontSize: 12, fontWeight: 700 }}>
        COMPETITIONS
      </Typography.Text>
      <Typography.Title level={2} style={{ margin: '8px 0' }}>比赛中心</Typography.Title>
      <Typography.Paragraph type="secondary">查看赛事安排，组队迎接下一场挑战。</Typography.Paragraph>

      {isAdmin && (
        <Card title="创建比赛（管理员）" style={{ marginTop: 16 }}>
          <Form<CreateForm>
            form={form}
            layout="vertical"
            onFinish={createContest}
            initialValues={{
              title: '', mode: 'individual',
              start: dayjs().add(1, 'hour'), end: dayjs().add(2, 'hour'), team_size: 4,
            }}
          >
            <Row gutter={12}>
              <Col xs={24} sm={12}>
                <Form.Item name="title" label="标题" rules={[{ required: true, message: '请输入标题' }]}>
                  <Input placeholder="例如：新生赛" />
                </Form.Item>
              </Col>
              <Col xs={24} sm={6}>
                <Form.Item name="mode" label="赛制">
                  <Select options={[{ value: 'individual', label: '个人赛' }, { value: 'team', label: '团队赛' }]} />
                </Form.Item>
              </Col>
              <Col xs={24} sm={6}>
                <Form.Item name="team_size" label="队伍人数上限">
                  <InputNumber min={1} max={20} style={{ width: '100%' }} />
                </Form.Item>
              </Col>
              <Col xs={24} sm={12}>
                <Form.Item name="start" label="开始时间" rules={[{ required: true, message: '请选择开始时间' }]}>
                  <DatePicker showTime style={{ width: '100%' }} />
                </Form.Item>
              </Col>
              <Col xs={24} sm={12}>
                <Form.Item name="end" label="结束时间" rules={[{ required: true, message: '请选择结束时间' }]}>
                  <DatePicker showTime style={{ width: '100%' }} />
                </Form.Item>
              </Col>
            </Row>
            <Button type="primary" htmlType="submit">创建比赛</Button>
          </Form>
        </Card>
      )}

      <Row gutter={[16, 16]} style={{ marginTop: 24 }}>
        {contests.map(c => (
          <Col key={c.id} xs={24} sm={12} lg={8}>
            <Card hoverable title={<Link to={`/contest/${c.id}`} style={{ color: 'inherit' }}>{c.title}</Link>}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                <div>
                  <span style={{ display: 'inline-flex', gap: 6, flexWrap: 'wrap' }}>
                    <span className={`ant-tag ant-tag-green`}>{c.mode === 'team' ? '团队赛' : '个人赛'}</span>
                    {c.can_manage && <span className="ant-tag ant-tag-geekblue">本场管理员</span>}
                    <span className="ant-tag">{contestStatusLabel(c.status)}</span>
                  </span>
                </div>
                <Typography.Text type="secondary">开始 {formatTime(c.start_at)}</Typography.Text>
                <Typography.Text type="secondary">结束 {formatTime(c.end_at)}</Typography.Text>
                {isAdmin && (
                  <div>
                    <Popconfirm
                      title={`确定删除比赛「${c.title}」？`}
                      description="其报名、题目、成绩都会一并删除，且不可恢复。"
                      okText="删除" cancelText="取消" okButtonProps={{ danger: true }}
                      onConfirm={() => removeContest(c)}
                    >
                      <Button danger size="small">删除比赛</Button>
                    </Popconfirm>
                  </div>
                )}
              </div>
            </Card>
          </Col>
        ))}
      </Row>
      {!contests.length && <Empty description="暂无比赛" style={{ marginTop: 40 }} />}
    </div>
  )
}
