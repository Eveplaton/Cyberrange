import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  App as AntdApp, Button, Card, Col, Empty, Form, Input, InputNumber, Popconfirm, Row, Select,
  Space, Table, Tabs, Tag, Typography,
} from 'antd'
import type { TableProps } from 'antd'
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
interface ChallengeForm {
  title: string
  category: string
  difficulty: string
  description: string
  points: number
  flag: string
  kind: string
}

const CATEGORIES = ['Web', 'Pwn', 'Crypto', 'Misc', 'Reverse']
const DIFFICULTIES = ['easy', 'medium', 'hard', 'insane']

export default function Contest() {
  const { id } = useParams()
  const cid = Number(id)
  const { me } = useAuth()
  const { message } = AntdApp.useApp()
  const isAdmin = me?.role === 'admin'

  const [contest, setContest] = useState<ContestInfo | null>(null)
  const [challenges, setChallenges] = useState<Challenge[]>([])
  const [participation, setParticipation] = useState<Participation>({ team: null })
  const [board, setBoard] = useState<BoardRow[]>([])
  const [participants, setParticipants] = useState<Participant[]>([])
  const [tab, setTab] = useState('challenges')
  const [category, setCategory] = useState('')
  const [difficulty, setDifficulty] = useState('')
  const [current, setCurrent] = useState<Challenge | null>(null)
  const [teamName, setTeamName] = useState('')
  const [inviteCode, setInviteCode] = useState('')
  const [chForm] = Form.useForm<ChallengeForm>()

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
    try { await fn() } catch (e) { message.error((e as Error).message) }
  }

  async function register() {
    await run(async () => { await api(`/contests/${cid}/register`, 'POST'); message.success('报名成功'); await load() })
  }
  async function createTeam() {
    await run(async () => { await api(`/contests/${cid}/teams`, 'POST', { name: teamName }); setTeamName(''); message.success('队伍已创建'); await load() })
  }
  async function joinTeam() {
    await run(async () => { await api(`/contests/${cid}/teams/join`, 'POST', { code: inviteCode }); setInviteCode(''); message.success('已加入队伍'); await load() })
  }
  async function enterPlay() {
    await run(async () => { await api(`/contests/${cid}/play`); setTab('challenges'); await load() })
  }
  async function publishContest() {
    await run(async () => { await api(`/contests/${cid}/publish`, 'POST'); message.success('比赛已开赛'); await load() })
  }
  async function publishChallenge(challengeId: number) {
    await run(async () => { await api(`/contests/${cid}/challenges/${challengeId}/publish`, 'POST'); await load() })
  }
  async function removeChallenge(c: Challenge) {
    await run(async () => { await api(`/contests/${cid}/challenges/${c.id}`, 'DELETE'); await load() })
  }
  async function createChallenge(values: ChallengeForm) {
    await run(async () => {
      await api(`/contests/${cid}/challenges`, 'POST', {
        title: values.title, category: values.category, difficulty: values.difficulty,
        description: values.description, points: Number(values.points), flag: values.flag, kind: values.kind,
      })
      chForm.resetFields()
      message.success('题目已保存为草稿，点题目卡片上的“发布”对选手可见')
      await load()
    })
  }

  const filtered = challenges.filter(c =>
    (!category || c.category === category) && (!difficulty || c.difficulty === difficulty))

  const boardColumns: TableProps<BoardRow>['columns'] = [
    { title: '名次', dataIndex: 'rank', key: 'rank', width: 80 },
    { title: '队伍', dataIndex: 'name', key: 'name' },
    { title: '得分', dataIndex: 'score', key: 'score', width: 100 },
  ]
  const participantColumns: TableProps<Participant>['columns'] = [
    { title: '编号', dataIndex: 'id', key: 'id', width: 100 },
    { title: '用户名', dataIndex: 'username', key: 'username' },
  ]

  const challengesTab = (
    <div>
      {isAdmin && (
        <Card title="创建题目（管理员）" style={{ marginBottom: 20 }}>
          <Form<ChallengeForm>
            form={chForm}
            layout="vertical"
            onFinish={createChallenge}
            initialValues={{ title: '', category: 'Web', difficulty: 'easy', description: '', points: 100, flag: '', kind: 'attachment' }}
          >
            <Row gutter={12}>
              <Col xs={24} md={10}>
                <Form.Item name="title" label="标题" rules={[{ required: true, message: '请输入标题' }]}>
                  <Input />
                </Form.Item>
              </Col>
              <Col xs={8} md={4}>
                <Form.Item name="category" label="分类">
                  <Select options={CATEGORIES.map(c => ({ value: c, label: c }))} />
                </Form.Item>
              </Col>
              <Col xs={8} md={4}>
                <Form.Item name="difficulty" label="难度">
                  <Select options={DIFFICULTIES.map(d => ({ value: d, label: d }))} />
                </Form.Item>
              </Col>
              <Col xs={8} md={3}>
                <Form.Item name="points" label="分值">
                  <InputNumber min={1} style={{ width: '100%' }} />
                </Form.Item>
              </Col>
              <Col xs={24} md={3}>
                <Form.Item name="kind" label="类型">
                  <Select options={[{ value: 'attachment', label: '附件题' }, { value: 'docker', label: 'Docker 题' }]} />
                </Form.Item>
              </Col>
              <Col xs={24} md={12}>
                <Form.Item name="description" label="说明">
                  <Input.TextArea rows={3} />
                </Form.Item>
              </Col>
              <Col xs={24} md={12}>
                <Form.Item name="flag" label="Flag（不会明文保存）" rules={[{ required: true, message: '请输入 Flag' }]}>
                  <Input.Password placeholder="flag{...}" />
                </Form.Item>
              </Col>
            </Row>
            <Button type="primary" htmlType="submit">保存草稿</Button>
          </Form>
        </Card>
      )}

      <Space style={{ marginBottom: 16 }} wrap>
        <Select
          allowClear placeholder="全部分类" style={{ width: 140 }}
          value={category || undefined}
          options={CATEGORIES.map(c => ({ value: c, label: c }))}
          onChange={v => setCategory(v ?? '')}
        />
        <Select
          allowClear placeholder="全部难度" style={{ width: 140 }}
          value={difficulty || undefined}
          options={DIFFICULTIES.map(d => ({ value: d, label: d }))}
          onChange={v => setDifficulty(v ?? '')}
        />
      </Space>

      <Row gutter={[16, 16]}>
        {filtered.map(c => (
          <Col key={c.id} xs={24} sm={12} lg={8}>
            <Card hoverable onClick={() => setCurrent(c)}>
              <Space wrap size={4}>
                {c.category && <Tag color="green">{c.category}</Tag>}
                {c.solved && <Tag color="blue">已解决</Tag>}
                {isAdmin && !c.published && (
                  <Button size="small" onClick={e => { e.stopPropagation(); publishChallenge(c.id) }}>发布</Button>
                )}
                {isAdmin && (
                  <Popconfirm
                    title={`确定删除题目「${c.title}」？`}
                    description="相关提交与得分会一并删除。"
                    okText="删除" cancelText="取消" okButtonProps={{ danger: true }}
                    onConfirm={() => removeChallenge(c)}
                  >
                    <Button size="small" danger onClick={e => e.stopPropagation()}>删除</Button>
                  </Popconfirm>
                )}
              </Space>
              <Typography.Title level={4} style={{ margin: '10px 0 4px' }}>{c.title}</Typography.Title>
              <Typography.Text type="secondary">
                {c.points} 分 · {c.difficulty}{isAdmin ? ` · ${c.published ? '已发布' : '草稿'}` : ''}
              </Typography.Text>
            </Card>
          </Col>
        ))}
      </Row>
      {!filtered.length && <Empty description="暂无题目（报名且比赛开始后可见）" style={{ marginTop: 24 }} />}
      {current && (
        <ChallengeDetail contestId={cid} challenge={current} onClose={() => { setCurrent(null); load() }} />
      )}
    </div>
  )

  const teamTab = (
    <Card style={{ maxWidth: 560 }}>
      {contest?.mode === 'individual' ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <Typography.Text>
            报名状态：{participation.team ? `已报名（${participation.team.name}）` : '尚未报名'}
          </Typography.Text>
          {!participation.team && <div><Button type="primary" onClick={register}>报名</Button></div>}
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {participation.team ? (
            <div>
              <Typography.Text>队伍：{participation.team.name}</Typography.Text>
              {participation.team.invite_code && (
                <div style={{ marginTop: 6 }}>
                  <Typography.Text code>邀请码：{participation.team.invite_code}</Typography.Text>
                </div>
              )}
            </div>
          ) : (
            <div>
              <Typography.Text>创建队伍</Typography.Text>
              <Space style={{ marginTop: 6 }} wrap>
                <Input value={teamName} onChange={e => setTeamName(e.target.value)} placeholder="队伍名称" style={{ width: 260 }} />
                <Button type="primary" onClick={createTeam}>创建</Button>
              </Space>
            </div>
          )}
          <div>
            <Typography.Text>加入队伍</Typography.Text>
            <Space style={{ marginTop: 6 }} wrap>
              <Input value={inviteCode} onChange={e => setInviteCode(e.target.value)} placeholder="邀请码" style={{ width: 260 }} />
              <Button onClick={joinTeam}>加入</Button>
            </Space>
          </div>
        </div>
      )}
      {participation.team && (
        <div style={{ marginTop: 16 }}>
          <Button type="primary" onClick={enterPlay}>进入参赛区</Button>
        </div>
      )}
    </Card>
  )

  return (
    <div>
      <Link to="/" style={{ color: 'var(--green)' }}>← 返回比赛中心</Link>
      {contest && (
        <div style={{ marginTop: 12 }}>
          <Typography.Title level={2} style={{ margin: '8px 0' }}>{contest.title}</Typography.Title>
          <Space wrap>
            <Typography.Text type="secondary">
              {formatTime(contest.start_at)} — {formatTime(contest.end_at)} · {contestStatusLabel(contest.status)}
            </Typography.Text>
            {contest.can_manage && <Tag color="geekblue">本场管理员</Tag>}
            {isAdmin && contest.status === 'draft' && (
              <Button type="primary" onClick={publishContest}>开赛</Button>
            )}
          </Space>
        </div>
      )}

      <Tabs
        activeKey={tab}
        onChange={k => { setTab(k); setCurrent(null) }}
        style={{ marginTop: 12 }}
        items={[
          { key: 'challenges', label: '题目', children: challengesTab },
          { key: 'team', label: '报名与队伍', children: teamTab },
          {
            key: 'board',
            label: '排行榜',
            children: (
              <Table<BoardRow>
                rowKey="team_id"
                dataSource={board}
                pagination={false}
                columns={boardColumns}
                onRow={record => ({ style: participation.team?.id === record.team_id ? { fontWeight: 700 } : undefined })}
                locale={{ emptyText: '暂无成绩' }}
              />
            ),
          },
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
