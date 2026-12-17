import { useCallback, useEffect, useState } from 'react'
import { App as AntdApp, Button, Input, Popconfirm, Space, Table, Tag, Typography } from 'antd'
import type { TableProps } from 'antd'
import { api } from '../api'

interface Participant { id: number; number: number; username: string; status: string }

export default function ParticipantManager({ contestId }: { contestId: number }) {  // 本场名单管理：查看 / 按用户名添加 / 移除
  const { message } = AntdApp.useApp()
  const [participants, setParticipants] = useState<Participant[]>([])
  const [username, setUsername] = useState('')
  const [adding, setAdding] = useState(false)
  const [removingId, setRemovingId] = useState<number | null>(null)
  const [togglingId, setTogglingId] = useState<number | null>(null)

  const load = useCallback(async () => {
    try {
      const r = await api<{ data: Participant[] }>(`/contests/${contestId}/participants`)
      setParticipants(r.data || [])
    } catch (e) {
      message.error((e as Error).message)
    }
  }, [contestId])

  useEffect(() => { load() }, [load])

  async function addParticipant() {  // 按用户名把用户加入本场名单
    const name = username.trim()
    if (!name) {
      message.warning('请输入要添加的用户名')
      return
    }
    setAdding(true)
    try {
      const r = await api(`/contests/${contestId}/participants`, 'POST', { username: name })
      message.success(r.message || '已添加到本场名单')
      setUsername('')
      await load()
    } catch (e) {
      message.error((e as Error).message)
    } finally {
      setAdding(false)
    }
  }

  async function removeParticipant(p: Participant) {  // 把用户移出本场名单
    setRemovingId(p.id)
    try {
      const r = await api(`/contests/${contestId}/participants/${p.id}`, 'DELETE')
      message.success(r.message || '已从本场名单移除')
      await load()
    } catch (e) {
      message.error((e as Error).message)
    } finally {
      setRemovingId(null)
    }
  }

  async function toggleStatus(p: Participant, status: 'active' | 'banned') {  // 停用 / 启用本场选手
    setTogglingId(p.id)
    try {
      const r = await api(`/contests/${contestId}/participants/${p.id}/status`, 'PATCH', { status })
      message.success(r.message || (status === 'banned' ? '已停用' : '已启用'))
      await load()
    } catch (e) {
      message.error((e as Error).message)
    } finally {
      setTogglingId(null)
    }
  }

  const columns: TableProps<Participant>['columns'] = [
    { title: '编号', dataIndex: 'number', key: 'number', width: 100 },
    { title: '用户名', dataIndex: 'username', key: 'username' },
    {
      title: '状态', dataIndex: 'status', key: 'status', width: 100,
      render: (s: string) => (
        <Tag color={s === 'active' ? 'green' : 'red'}>{s === 'active' ? '已启用' : '已停用'}</Tag>
      ),
    },
    {
      title: '操作', key: 'actions', width: 200,
      render: (_: unknown, p: Participant) => (
        <Space size={4} wrap>
          {p.status === 'active' ? (
            <Popconfirm
              title={`确定停用选手「${p.username}」？`}
              description="停用后该选手仍在本场名单中，但无法进入参赛区。"
              okText="停用" cancelText="取消"
              onConfirm={() => toggleStatus(p, 'banned')}
            >
              <Button size="small" loading={togglingId === p.id}>停用</Button>
            </Popconfirm>
          ) : (
            <Button size="small" loading={togglingId === p.id} onClick={() => toggleStatus(p, 'active')}>
              启用
            </Button>
          )}
          <Popconfirm
            title="确定将该用户移出本场名单？"
            description={`将「${p.username}」移出后，其本场报名与参赛区资格会一并取消。`}
            okText="移除" cancelText="取消" okButtonProps={{ danger: true }}
            onConfirm={() => removeParticipant(p)}
          >
            <Button size="small" danger loading={removingId === p.id}>移除</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div>
      <Space wrap style={{ marginBottom: 12 }}>
        <Typography.Text>添加选手：</Typography.Text>
        <Input
          value={username}
          onChange={e => setUsername(e.target.value)}
          onPressEnter={addParticipant}
          style={{ width: 220 }}
        />
        <Button type="primary" onClick={addParticipant} loading={adding}>添加到名单</Button>
      </Space>
      <Table<Participant>
        rowKey="id"
        dataSource={participants}
        columns={columns}
        pagination={false}
        locale={{ emptyText: '暂无报名选手' }}
      />
    </div>
  )
}
