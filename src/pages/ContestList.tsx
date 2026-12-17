import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  App as AntdApp, Button, Card, Col, DatePicker, Empty, Form, Input, Popconfirm, Row, Space, Tag, Typography,
} from 'antd'
import type { Dayjs } from 'dayjs'
import dayjs from 'dayjs'
import { api } from '../api'
import { useAuth } from '../auth-context'
import { contestStatusLabel, formatTime } from '../format'

interface Contest {
  id: number
  title: string
  start_at: number | null
  end_at: number | null
  status: string
  can_manage?: boolean
  registered?: boolean
  participant_status?: string | null
}

interface CreateForm {
  title: string
  start: Dayjs
  end: Dayjs
}

export default function ContestList() {  // 赛事列表：查看赛事安排；报名/进入参赛区；有管理赛事权限的账号可创建比赛
  const { me } = useAuth()
  const { message } = AntdApp.useApp()
  const navigate = useNavigate()
  const [contests, setContests] = useState<Contest[]>([])
  const [form] = Form.useForm<CreateForm>()
  const perms = me?.permissions || []
  const canCreate = me?.role === 'admin' || perms.includes('contest:manage')

  async function load() {  // 拉取赛事列表
    try {
      setContests(await api<Contest[]>('/contests'))
    } catch (e) {
      message.error((e as Error).message)
    }
  }

  useEffect(() => { load() }, [])

  async function createContest(values: CreateForm) {  // 创建比赛（后端校验 contest:manage 权限）
    try {
      await api('/contests', 'POST', {
        title: values.title.trim(),
        start_at: Math.floor(values.start.valueOf() / 1000),
        end_at: Math.floor(values.end.valueOf() / 1000),
      })
      message.success('比赛已创建')
      form.resetFields()
      form.setFieldsValue({ start: dayjs().add(1, 'day'), end: dayjs().add(2, 'day') })
      await load()
    } catch (e) {
      message.error((e as Error).message)
    }
  }

  async function registerContest(c: Contest) {  // 列表页直接报名（个人赛）
    try {
      const r = await api(`/contests/${c.id}/register`, 'POST')
      message.success(r.message || '报名成功')
      await load()
    } catch (e) {
      message.error((e as Error).message)
    }
  }

  async function removeContest(c: Contest) {  // 删除比赛（级联清理本场报名/名单等数据）
    try {
      const res = await api(`/contests/${c.id}`, 'DELETE')
      message.success(res.message || '比赛已删除')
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
      <Typography.Title level={2} style={{ margin: '8px 0' }}>赛事</Typography.Title>
      <Typography.Paragraph type="secondary">查看赛事安排，进入赛事详情报名参赛。</Typography.Paragraph>

      {canCreate && (
        <Card title="创建比赛" style={{ marginTop: 16 }}>
          <Form<CreateForm>
            form={form}
            layout="vertical"
            onFinish={createContest}
            initialValues={{ start: dayjs().add(1, 'day'), end: dayjs().add(2, 'day') }}
          >
            <Row gutter={12}>
              <Col xs={24} md={8}>
                <Form.Item name="title" label="标题" rules={[{ required: true, message: '请输入比赛标题' }]}>
                  <Input />
                </Form.Item>
              </Col>
              <Col xs={24} md={8}>
                <Form.Item name="start" label="开始时间" rules={[{ required: true, message: '请选择开始时间' }]}>
                  <DatePicker showTime style={{ width: '100%' }} />
                </Form.Item>
              </Col>
              <Col xs={24} md={8}>
                <Form.Item
                  name="end"
                  label="结束时间"
                  dependencies={['start']}
                  rules={[
                    { required: true, message: '请选择结束时间' },
                    ({ getFieldValue }) => ({
                      validator(_, value) {
                        const start = getFieldValue('start')
                        if (!value || !start || value.valueOf() > start.valueOf()) return Promise.resolve()
                        return Promise.reject(new Error('结束时间必须晚于开始时间'))
                      },
                    }),
                  ]}
                >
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
                  <Tag>{contestStatusLabel(c.status)}</Tag>
                  {c.can_manage && <Tag color="geekblue">本场管理员</Tag>}
                  {c.registered && c.participant_status === 'banned' && <Tag color="red">参赛资格已停用</Tag>}
                </div>
                <Typography.Text type="secondary">开始 {formatTime(c.start_at)}</Typography.Text>
                <Typography.Text type="secondary">结束 {formatTime(c.end_at)}</Typography.Text>
                <Space size={4} wrap>
                  {!c.can_manage && (
                    c.registered ? (
                      c.participant_status === 'active' ? (
                        <Button type="primary" size="small" onClick={() => navigate(`/contest/${c.id}/play`)}>
                          进入参赛区
                        </Button>
                      ) : (
                        <Button size="small" onClick={() => navigate(`/contest/${c.id}`)}>查看赛事详情</Button>
                      )
                    ) : (
                      <Button type="primary" size="small" onClick={() => registerContest(c)}>报名参赛</Button>
                    )
                  )}
                  {c.can_manage && (
                    <Button size="small" onClick={() => navigate('/manage')}>管理名单</Button>
                  )}
                  {canCreate && (
                    <Popconfirm
                      title={`确定删除比赛「${c.title}」？`}
                      description="该比赛的报名、名单与相关数据会一并删除，且不可恢复。"
                      okText="删除" cancelText="取消" okButtonProps={{ danger: true }}
                      onConfirm={() => removeContest(c)}
                    >
                      <Button danger size="small">删除比赛</Button>
                    </Popconfirm>
                  )}
                </Space>
              </div>
            </Card>
          </Col>
        ))}
      </Row>
      {!contests.length && <Empty description="暂无赛事" style={{ marginTop: 40 }} />}
    </div>
  )
}
