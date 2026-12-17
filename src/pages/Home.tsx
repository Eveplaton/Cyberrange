import { useNavigate } from 'react-router-dom'
import { Button, Typography } from 'antd'
import { LoginOutlined } from '@ant-design/icons'

export default function Home() {  // 未登录首页：靶场介绍与登录入口
  const navigate = useNavigate()
  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center', paddingTop: 56 }}>
      <Typography.Text style={{ letterSpacing: 3, fontSize: 12, fontWeight: 700, color: 'var(--green-dim)' }}>
        CYBER RANGE
      </Typography.Text>
      <Typography.Title level={1} style={{ margin: '10px 0 8px' }}>网络靶场</Typography.Title>
      <Typography.Paragraph type="secondary" style={{ maxWidth: 560, fontSize: 16 }}>
        网络靶场基础运维开发平台：登录后查看赛事并报名参赛；管理员可在后台管理用户、角色与比赛。
      </Typography.Paragraph>
      <Button
        type="primary"
        size="large"
        icon={<LoginOutlined />}
        style={{ marginTop: 16 }}
        onClick={() => navigate('/login')}
      >
        登录
      </Button>
      <Typography.Text type="secondary" style={{ marginTop: 12, fontSize: 13 }}>
        还没有账号？进入登录页后点「创建账号」自行注册。
      </Typography.Text>
    </div>
  )
}
